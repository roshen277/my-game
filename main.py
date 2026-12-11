# ============================================================
# 1. IMPORTY I INICJALIZACJA
# ============================================================
# math - geometria; random - losowość; sys - zamykanie programu;
# pygame - okno, grafika, klawiatura i mysz.
import math
import random
import sys
import asyncio
import pygame

pygame.init()
WIDTH, HEIGHT, FPS = 1100, 700, 60
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Dungeon Runner")
clock = pygame.time.Clock()

FONT = pygame.font.SysFont("consolas", 19)
SMALL = pygame.font.SysFont("consolas", 14)
BIG = pygame.font.SysFont("consolas", 48, bold=True)
TITLE = pygame.font.SysFont("consolas", 66, bold=True)

BG=(13,15,25); PANEL=(25,29,44); PANEL2=(35,41,59)
WHITE=(235,239,250); MUTED=(150,160,180); CYAN=(57,205,235)
BLUE=(45,115,245); GOLD=(245,190,70); RED=(225,75,85)
GREEN=(85,210,125); PURPLE=(165,110,235); WALL=(57,61,78)
FLOOR=(37,40,54)

controls = {
    "Move up": pygame.K_w, "Move down": pygame.K_s,
    "Move left": pygame.K_a, "Move right": pygame.K_d,
    "Shoot": pygame.K_SPACE, "Dash": pygame.K_LSHIFT,
    "Interact": pygame.K_e, "Inspect weapon": pygame.K_f,
}
control_order=list(controls)

# ============================================================
# 2. KONFIGURACJA BRONI I POSTACI
# ============================================================
# Każda broń ma własne obrażenia, tempo ataku, magazynek i rozrzut.
WEAPONS = {
    "Pistol":  dict(damage=18, rate=.32, speed=650, count=1, spread=0.00, color=GOLD, mag=12, reload=1.0, kind="Pociski"),
    "Rifle":   dict(damage=11, rate=.11, speed=780, count=1, spread=.025, color=CYAN, mag=30, reload=1.45, kind="Pociski"),
    "Shotgun": dict(damage=10, rate=.62, speed=570, count=5, spread=.34, color=(255,145,80), mag=6, reload=1.7, kind="Śrut"),
    "Bow":     dict(damage=30, rate=.55, speed=850, count=1, spread=.015, color=GREEN, mag=8, reload=1.25, kind="Strzały"),
    "Wand":    dict(damage=22, rate=.42, speed=510, count=1, spread=.08, color=PURPLE, mag=10, reload=1.3, kind="Kule magii"),
    "Knife":   dict(damage=42, rate=.28, speed=0, count=1, spread=0, color=WHITE, mag=99, reload=0, kind="Atak wręcz"),
}
# Pełny katalog sklepu. Przy każdym ukończeniu lochu losowane są 3 różne oferty.
SHOP_CATALOG = {
    "heal":     {"name":"MIKSTURA ZDROWIA", "desc":"Odzyskaj do 40 punktów HP.", "cost":5},
    "damage":   {"name":"MOCNIEJSZA BROŃ", "desc":"Zwiększa obrażenia o 15%.", "cost":12},
    "health":   {"name":"WIĘCEJ ZDROWIA", "desc":"Maksymalne HP i aktualne HP +20.", "cost":15},
    "speed":    {"name":"LEKKIE BUTY", "desc":"Zwiększ szybkość ruchu o 20.", "cost":10},
    "firerate": {"name":"SZYBKIE ŁADOWANIE", "desc":"Atakujesz o 10% szybciej.", "cost":14},
    "dash":     {"name":"ENERGIA UNIKU", "desc":"Skróć czas odnowienia uniku.", "cost":12},
    "ammo":     {"name":"AMUNICJA", "desc":"Uzupełnij magazynek aktualnej broni.", "cost":4},
    "weapon":   {"name":"NOWA BROŃ", "desc":"Wylosuj inną broń i pełny magazynek.", "cost":22},
    "armor":    {"name":"WZMOCNIONA ZBROJA", "desc":"Otrzymaj 25 punktów dodatkowego leczenia.", "cost":9},
}

CHAR_COLORS=[(75,190,245),(220,180,95),(175,115,235)]
CHAR_NAMES=["WĘDROWIEC","RYCERZ","MAG"]

def draw_text(s, text, x, y, color=WHITE, font=FONT, center=False):
    img=font.render(str(text),True,color); r=img.get_rect()
    r.center=(x,y) if center else (r.x,r.y)
    if not center: r.topleft=(x,y)
    s.blit(img,r); return r

def panel(s, rect, color=PANEL, border=(65,75,100), radius=12):
    pygame.draw.rect(s,color,rect,border_radius=radius)
    pygame.draw.rect(s,border,rect,2,border_radius=radius)

def button(s, rect, label, mouse, selected=False):
    h=rect.collidepoint(mouse); c=(55,72,105) if h or selected else PANEL2
    pygame.draw.rect(s,c,rect,border_radius=10)
    pygame.draw.rect(s,CYAN if h or selected else (75,85,110),rect,2,border_radius=10)
    draw_text(s,label,rect.centerx,rect.centery,WHITE,FONT,True)

def key_name(k): return pygame.key.name(k).upper()

def make_dungeon():
    rooms={(0,0)}; frontier=[(0,0)]; target=random.randint(9,13)
    while frontier and len(rooms)<target:
        cur=random.choice(frontier)
        ns=[(cur[0]+1,cur[1]),(cur[0]-1,cur[1]),(cur[0],cur[1]+1),(cur[0],cur[1]-1)]
        random.shuffle(ns); added=False
        for n in ns:
            if n not in rooms and -3<=n[0]<=3 and -3<=n[1]<=3:
                if sum(1 for r in rooms if abs(r[0]-n[0])+abs(r[1]-n[1])==1)<=2:
                    rooms.add(n); frontier.append(n); added=True; break
        if not added: frontier.remove(cur)
    return rooms

def farthest_room(rooms, start=(0,0)):
    distances={start:0}; queue=[start]
    while queue:
        a=queue.pop(0)
        for b in [(a[0]+1,a[1]),(a[0]-1,a[1]),(a[0],a[1]+1),(a[0],a[1]-1)]:
            if b in rooms and b not in distances:
                distances[b]=distances[a]+1; queue.append(b)
    return max(distances,key=distances.get)

# ============================================================
# 3. OBIEKTY GRY: GRACZ, PRZECIWNICY I POCISKI
# ============================================================
class Player:
    def __init__(self, color):
        self.x=WIDTH/2; self.y=HEIGHT/2+65
        self.hp=self.max_hp=100; self.speed=235; self.radius=13
        self.cooldown=0; self.dash_time=0; self.invuln=0
        self.weapon="Pistol"; self.color=color; self.aim=(1,0)
        self.ammo=WEAPONS[self.weapon]["mag"]; self.reloading=0
        self.walk=0
        # Ulepszenia zdobywane podczas awansów na kolejne poziomy.
        self.damage_multiplier=1.0
        self.fire_rate_multiplier=1.0
        self.dash_cooldown=0; self.dash_cooldown_max=.85

    def equip(self,name):
        self.weapon=name; self.ammo=WEAPONS[name]["mag"]; self.reloading=0; self.cooldown=0

    def update(self,dt,keys,obstacles):
        dx=keys[controls["Move right"]]-keys[controls["Move left"]]
        dy=keys[controls["Move down"]]-keys[controls["Move up"]]
        length=math.hypot(dx,dy)
        if length: dx/=length; dy/=length; self.aim=(dx,dy); self.walk+=dt*12
        speed=self.speed*(2.1 if self.dash_time>0 else 1)
        ox,oy=self.x,self.y
        self.x+=dx*speed*dt; self.y+=dy*speed*dt
        self.x=max(43,min(WIDTH-43,self.x)); self.y=max(78,min(HEIGHT-43,self.y))
        if any(o.inflate(28,28).collidepoint(self.x,self.y) for o in obstacles):
            self.x,self.y=ox,self.y
            if any(o.inflate(28,28).collidepoint(self.x,self.y) for o in obstacles):
                self.x,self.y=ox,oy
        self.cooldown=max(0,self.cooldown-dt)
        self.dash_time=max(0,self.dash_time-dt)
        self.dash_cooldown=max(0,self.dash_cooldown-dt)
        self.invuln=max(0,self.invuln-dt)
        if self.reloading>0:
            self.reloading=max(0,self.reloading-dt)
            if self.reloading==0: self.ammo=WEAPONS[self.weapon]["mag"]

    def draw(self,s):
        if self.invuln>0 and int(self.invuln*18)%2==0: return
        x,y=int(self.x),int(self.y); bob=math.sin(self.walk)*2
        # shadow, boots, legs, torso, arms, head, hair/helmet and face
        pygame.draw.ellipse(s,(7,9,17),(x-17,y+12,34,10))
        pygame.draw.line(s,(35,40,58),(x-6,y+7),(x-8,y+17+bob),6)
        pygame.draw.line(s,(35,40,58),(x+6,y+7),(x+8,y+17-bob),6)
        pygame.draw.polygon(s,self.color,[(x-12,y-8),(x+12,y-8),(x+15,y+10),(x,y+15),(x-15,y+10)])
        pygame.draw.line(s,(205,215,230),(x-12,y-4),(x-19,y+5),5)
        pygame.draw.line(s,(205,215,230),(x+12,y-4),(x+19,y+5),5)
        pygame.draw.circle(s,(225,190,155),(x,y-17),10)
        pygame.draw.arc(s,(35,29,36),(x-11,y-29,22,19),math.pi,2*math.pi,5)
        pygame.draw.circle(s,(30,30,40),(x-4,y-18),1); pygame.draw.circle(s,(30,30,40),(x+4,y-18),1)
        ax,ay=self.aim
        pygame.draw.line(s,(55,45,40),(x+ax*8,y+ay*8),(x+ax*25,y+ay*25),6)
        pygame.draw.circle(s,(185,195,210),(int(x+ax*24),int(y+ay*24)),4)

class Enemy:
    def __init__(self,x,y,kind="slime"):
        self.x=x; self.y=y; self.kind=kind; self.radius=16 if kind=="slime" else 19
        self.hp=35 if kind=="slime" else 55
        self.max_hp=self.hp; self.speed=random.randint(65,95) if kind=="slime" else random.randint(45,65)
        self.hit_flash=0; self.attack_cd=random.random()
    def update(self,dt,p):
        dx,dy=p.x-self.x,p.y-self.y; d=max(1,math.hypot(dx,dy))
        if d>34: self.x+=dx/d*self.speed*dt; self.y+=dy/d*self.speed*dt
        self.attack_cd-=dt
        if d<self.radius+p.radius+2 and self.attack_cd<=0:
            if p.invuln<=0: p.hp-=9; p.invuln=.65
            self.attack_cd=.8
        self.hit_flash=max(0,self.hit_flash-dt)
    def draw(self,s):
        x,y=int(self.x),int(self.y)
        if self.kind=="slime":
            c=WHITE if self.hit_flash else (95,205,120)
            pygame.draw.ellipse(s,(12,15,25),(x-17,y+8,34,9))
            pygame.draw.ellipse(s,c,(x-16,y-13,32,29))
            pygame.draw.circle(s,BG,(x-5,y-3),3); pygame.draw.circle(s,BG,(x+6,y-3),3)
        else:
            c=WHITE if self.hit_flash else (190,95,105)
            pygame.draw.ellipse(s,(12,15,25),(x-21,y+11,42,10))
            pygame.draw.polygon(s,c,[(x-17,y-15),(x+17,y-15),(x+20,y+13),(x,y+19),(x-20,y+13)])
            pygame.draw.polygon(s,(105,45,60),[(x-12,y-14),(x-20,y-27),(x-4,y-18)])
            pygame.draw.polygon(s,(105,45,60),[(x+12,y-14),(x+20,y-27),(x+4,y-18)])
            pygame.draw.circle(s,BG,(x-6,y-3),3); pygame.draw.circle(s,BG,(x+6,y-3),3)
        pygame.draw.rect(s,RED,(x-19,y-self.radius-12,38,4),border_radius=2)
        pygame.draw.rect(s,GREEN,(x-19,y-self.radius-12,38*max(0,self.hp)/self.max_hp,4),border_radius=2)

class Bullet:
    def __init__(self,x,y,dx,dy,damage,speed,color):
        self.x=x; self.y=y; self.dx=dx; self.dy=dy; self.damage=damage; self.speed=speed; self.color=color; self.life=1.5
    def update(self,dt): self.x+=self.dx*self.speed*dt; self.y+=self.dy*self.speed*dt; self.life-=dt
    def draw(self,s): pygame.draw.circle(s,self.color,(int(self.x),int(self.y)),5)

# ============================================================
# 4. GŁÓWNA LOGIKA GRY, POKOJE I MECHANIKI
# ============================================================
class Game:
    def __init__(self):
        self.state="title"; self.selected_character=0; self.pending_control=None; self.return_to_pause=False
        self.player=Player(CHAR_COLORS[0]); self.message=""; self.message_timer=0
        # Ekonomia i doświadczenie są zachowywane podczas kolejnych lochów.
        self.coins=0
        self.level=1
        self.xp=0
        self.xp_next=50
        self.pickups=[]
        self.upgrade_choices=[]
        self.shop_message=""
        self.shop_offers=[]
        self.new_dungeon(initial=True)

    def new_dungeon(self,initial=False):
        old_weapon=getattr(self.player,"weapon","Pistol")
        self.rooms=make_dungeon(); self.final_room=farthest_room(self.rooms)
        self.visited={(0,0)}; self.cleared={(0,0)}; self.current=(0,0)
        self.enemies=[]; self.bullets=[]; self.obstacles=[]; self.weapon_drop=None
        self.pickups=[]
        self.portal_alpha=0; self.portal_timer=0
        if initial or not hasattr(self,"player"):
            self.player=Player(CHAR_COLORS[self.selected_character])
        else:
            self.player.equip(old_weapon)
            self.player.hp=min(self.player.max_hp,self.player.hp+20)
        self.player.x=WIDTH/2; self.player.y=HEIGHT/2+10
        self.make_obstacles()
        self.message="Wyjdz z niebieskiego portalu i ruszaj do lochu."
        self.message_timer=3

    def make_obstacles(self):
        self.obstacles=[]
        for _ in range(random.randint(3,6)):
            for attempt in range(30):
                w=random.randint(55,115); h=random.randint(35,80)
                x=random.randint(95,WIDTH-95-w); y=random.randint(125,HEIGHT-100-h)
                r=pygame.Rect(x,y,w,h)
                if not r.inflate(170,140).collidepoint(WIDTH/2,HEIGHT/2+65) and not any(r.colliderect(o.inflate(25,25)) for o in self.obstacles):
                    self.obstacles.append(r); break

    def enter_room(self,room):
        self.current=room; self.visited.add(room); self.player.x=WIDTH/2; self.player.y=HEIGHT/2+65
        self.bullets.clear(); self.weapon_drop=None; self.pickups.clear(); self.make_obstacles()
        if room not in self.cleared:
            self.enemies=[]
            for _ in range(random.randint(3,5)):
                for attempt in range(40):
                    x=random.randint(130,WIDTH-130); y=random.randint(140,HEIGHT-120)
                    if math.hypot(x-WIDTH/2,y-HEIGHT/2)>140 and not any(o.inflate(40,40).collidepoint(x,y) for o in self.obstacles):
                        break
                self.enemies.append(Enemy(x,y,"brute" if random.random()<.22 else "slime"))
            self.message="Pokoj zajety! Pokonaj wszystkie potwory."
        else: self.enemies=[]
        self.message_timer=2.5

    def shoot(self):
        p=self.player; cfg=WEAPONS[p.weapon]
        if p.reloading>0 or p.cooldown>0: return
        if p.ammo<=0:
            if p.weapon!="Knife": p.reloading=cfg["reload"]
            return
        mx,my=pygame.mouse.get_pos(); dx=mx-p.x; dy=my-p.y; length=max(1,math.hypot(dx,dy)); dx/=length; dy/=length
        p.aim=(dx,dy)
        damage=cfg["damage"]*p.damage_multiplier
        if p.weapon=="Knife":
            for e in self.enemies:
                ex,ey=e.x-p.x,e.y-p.y
                if math.hypot(ex,ey)<88 and ex*dx+ey*dy>0: e.hp-=damage; e.hit_flash=.12
        else:
            for _ in range(cfg["count"]):
                a=math.atan2(dy,dx)+random.uniform(-cfg["spread"],cfg["spread"])
                self.bullets.append(Bullet(p.x+dx*20,p.y+dy*20,math.cos(a),math.sin(a),damage,cfg["speed"],cfg["color"]))
        p.ammo-=1; p.cooldown=cfg["rate"]*p.fire_rate_multiplier
        if p.ammo<=0 and p.weapon!="Knife": p.reloading=cfg["reload"]

    def open_drop(self,inspect=False):
        if not self.weapon_drop: return
        if math.hypot(self.player.x-self.weapon_drop["x"],self.player.y-self.weapon_drop["y"])>95: return
        if inspect:
            self.state="inspect"
        else:
            self.player.equip(self.weapon_drop["name"])
            self.message="Podniesiono: "+self.player.weapon
            self.message_timer=2
            self.weapon_drop=None

    def gain_xp(self, amount):
        """Dodaje doświadczenie i uruchamia ekran wyboru ulepszenia po awansie."""
        self.xp += amount
        if self.xp >= self.xp_next:
            self.xp -= self.xp_next
            self.level += 1
            self.xp_next = int(self.xp_next * 1.35)
            upgrades = [
                ("MOCNIEJSZA BROŃ", "+20% obrażeń"),
                ("SZYBKIE RĘCE", "Atak szybszy o 12%"),
                ("ZWINNOŚĆ", "+30 szybkości ruchu"),
                ("WIĘCEJ ZDROWIA", "+25 maks. HP i leczenie"),
                ("LEPSZY UNIK", "Krótsze odnowienie uniku"),
            ]
            self.upgrade_choices = random.sample(upgrades, 3)
            self.state = "levelup"
            self.message = f"Awans! Osiągnięto poziom {self.level}."
            self.message_timer = 3

    def apply_upgrade(self, name):
        """Wprowadza wybrane ulepszenie postaci."""
        p = self.player
        if name == "MOCNIEJSZA BROŃ":
            p.damage_multiplier *= 1.20
        elif name == "SZYBKIE RĘCE":
            p.fire_rate_multiplier *= .88
        elif name == "ZWINNOŚĆ":
            p.speed += 30
        elif name == "WIĘCEJ ZDROWIA":
            p.max_hp += 25
            p.hp = min(p.max_hp, p.hp + 25)
        elif name == "LEPSZY UNIK":
            p.dash_cooldown_max = max(.35, p.dash_cooldown_max - .15)
        self.state = "game"
        self.message = f"Wybrano ulepszenie: {name}"
        self.message_timer = 2.5

    def generate_shop_offers(self):
        """Losuje trzy różne przedmioty z całego katalogu sklepu."""
        keys = random.sample(list(SHOP_CATALOG.keys()), 3)
        self.shop_offers = [{"id": key, "bought": False} for key in keys]
        self.shop_message = "Wybierz maksymalnie trzy różne oferty."

    def buy_item(self, item):
        """Kupuje wybraną ofertę, jeśli gracz ma wystarczająco monet."""
        offer = next((o for o in self.shop_offers if o["id"] == item), None)
        if offer is None or offer["bought"]:
            return
        data = SHOP_CATALOG[item]
        cost = data["cost"]
        p = self.player
        if self.coins < cost:
            self.shop_message = f"Za mało monet! Potrzebujesz {cost}."
            self.message_timer = 2.5
            return
        if item == "heal" and p.hp >= p.max_hp:
            self.shop_message = "Masz już pełne zdrowie."
            self.message_timer = 2.5
            return
        if item == "ammo" and p.ammo >= WEAPONS[p.weapon]["mag"] and p.reloading <= 0:
            self.shop_message = "Magazynek jest już pełny."
            self.message_timer = 2.5
            return

        self.coins -= cost
        if item == "heal":
            healed = min(40, p.max_hp - p.hp)
            p.hp += healed
            self.shop_message = f"Uleczono {healed} HP!"
        elif item == "damage":
            p.damage_multiplier *= 1.15
            self.shop_message = "Obrażenia zwiększone o 15%!"
        elif item == "health":
            p.max_hp += 20
            p.hp += 20
            self.shop_message = "Maksymalne HP zwiększone o 20!"
        elif item == "speed":
            p.speed += 20
            self.shop_message = "Poruszasz się szybciej!"
        elif item == "firerate":
            p.fire_rate_multiplier *= .90
            self.shop_message = "Atakujesz szybciej!"
        elif item == "dash":
            p.dash_cooldown_max = max(.30, p.dash_cooldown_max - .12)
            self.shop_message = "Unik odnawia się szybciej!"
        elif item == "ammo":
            p.ammo = WEAPONS[p.weapon]["mag"]
            p.reloading = 0
            self.shop_message = "Magazynek uzupełniony!"
        elif item == "weapon":
            choices = [name for name in WEAPONS if name != p.weapon]
            new_weapon = random.choice(choices)
            p.equip(new_weapon)
            self.shop_message = f"Zdobyto broń: {new_weapon}!"
        elif item == "armor":
            healed = min(25, p.max_hp - p.hp)
            p.hp += healed
            self.shop_message = f"Zbroja pomogła odzyskać {healed} HP!"
        offer["bought"] = True
        self.message_timer = 2.5

    def leave_shop(self):
        self.new_dungeon()
        self.state = "game"
        self.message = "Nowy loch! Twoje zakupy i monety zostają z tobą."
        self.message_timer = 3

    def update(self,dt):
        keys=pygame.key.get_pressed(); p=self.player
        old=(p.x,p.y); p.update(dt,keys,self.obstacles)
        if keys[controls["Shoot"]] or pygame.mouse.get_pressed()[0]: self.shoot()
        if keys[controls["Dash"]] and p.dash_time<=0 and p.dash_cooldown<=0:
            dx=keys[controls["Move right"]]-keys[controls["Move left"]]
            dy=keys[controls["Move down"]]-keys[controls["Move up"]]
            if dx or dy:
                p.dash_time=.16
                p.dash_cooldown=p.dash_cooldown_max
                p.invuln=max(p.invuln,.22)
        for b in self.bullets[:]:
            b.update(dt)
            if b.life<=0 or not (0<b.x<WIDTH and 75<b.y<HEIGHT) or any(o.collidepoint(b.x,b.y) for o in self.obstacles):
                self.bullets.remove(b); continue
            for e in self.enemies:
                if math.hypot(e.x-b.x,e.y-b.y)<e.radius+5:
                    e.hp-=b.damage; e.hit_flash=.1
                    if b in self.bullets: self.bullets.remove(b)
                    break
        for e in self.enemies: e.update(dt,p)

        # Nagrody za pokonanych przeciwników: doświadczenie i losowe znajdźki.
        defeated=[e for e in self.enemies if e.hp<=0]
        for enemy in defeated:
            reward=18 if enemy.kind=="brute" else 10
            self.gain_xp(reward)
            if random.random()<.70:
                self.pickups.append({"type":"coin","x":enemy.x,"y":enemy.y,"life":12})
            if random.random()<.12:
                self.pickups.append({"type":"heart","x":enemy.x+12,"y":enemy.y,"life":12})

        # Znajdźki przyciągają się do gracza z bliska i są zbierane automatycznie.
        for item in self.pickups[:]:
            item["life"]-=dt
            distance=math.hypot(p.x-item["x"],p.y-item["y"])
            if distance<105 and distance>1:
                item["x"]+=(p.x-item["x"])/distance*150*dt
                item["y"]+=(p.y-item["y"])/distance*150*dt
            if distance<25:
                if item["type"]=="coin":
                    self.coins+=1
                    self.message="+1 MONETA"
                else:
                    p.hp=min(p.max_hp,p.hp+20)
                    self.message="+20 HP"
                self.message_timer=1.2
                self.pickups.remove(item)
            elif item["life"]<=0:
                self.pickups.remove(item)

        self.enemies=[e for e in self.enemies if e.hp>0]
        if not self.enemies and self.current not in self.cleared:
            self.cleared.add(self.current)
            if self.current!=self.final_room:
                choices=[w for w in WEAPONS if w!=p.weapon]
                self.weapon_drop={"name":random.choice(choices),"x":WIDTH/2,"y":HEIGHT/2}
                self.message="Pokoj oczyszczony! Bron lezy na ziemi."
            else:
                self.message="To ostatni pokoj. Fioletowy portal jest aktywny!"
            self.message_timer=3
        self.try_exit()
        self.message_timer=max(0,self.message_timer-dt)
        if p.hp<=0: self.state="dead"

    def try_exit(self):
        if self.enemies: return
        x,y=self.current
        if self.current==self.final_room:
            if math.hypot(self.player.x-WIDTH/2,self.player.y-HEIGHT/2)<48:
                self.generate_shop_offers()
                self.state = "shop"
                return
        # Drzwi są pośrodku każdej ściany. Przejście aktywuje się
        # dopiero po wejściu w ich otwór, a nie przy dowolnym rogu pokoju.
        in_vertical_door = abs(self.player.x-WIDTH/2) < 58
        in_horizontal_door = abs(self.player.y-HEIGHT/2) < 58
        checks=[
            (self.player.x>WIDTH-53 and in_horizontal_door,(x+1,y)),
            (self.player.x<53 and in_horizontal_door,(x-1,y)),
            (self.player.y>HEIGHT-53 and in_vertical_door,(x,y+1)),
            (self.player.y<105 and in_vertical_door,(x,y-1)),
        ]
        for yes,r in checks:
            if yes and r in self.rooms:
                self.enter_room(r); return

    def interact(self):
        if self.weapon_drop: self.open_drop(False)

    def inspect(self):
        if self.weapon_drop: self.open_drop(True)

    def draw_portal(self,x,y,color,label):
        pygame.draw.ellipse(screen,(8,10,20),(x-39,y+26,78,18))
        pygame.draw.ellipse(screen,(22,35,75),(x-34,y-37,68,78))
        pygame.draw.ellipse(screen,color,(x-29,y-35,58,74),5)
        pygame.draw.ellipse(screen,(220,240,255),(x-19,y-28,38,58),2)
        pygame.draw.arc(screen,(255,255,255),(x-24,y-31,48,65),.4,2.6,2)
        draw_text(screen,label,x,y+48,color,SMALL,True)

    def draw_room(self):
        screen.fill(BG)
        for x in range(24,WIDTH-24,48):
            for y in range(82,HEIGHT-24,48):
                pygame.draw.rect(screen,FLOOR,(x,y,46,46),border_radius=3)
                pygame.draw.circle(screen,(44,47,62),(x+23,y+23),1)
        pygame.draw.rect(screen,WALL,(12,72,WIDTH-24,HEIGHT-84),12,border_radius=12)
        x,y=self.current
        doors=[((WIDTH-24,HEIGHT//2-53,30,106),(x+1,y)),((-6,HEIGHT//2-53,30,106),(x-1,y)),
               ((WIDTH//2-53,HEIGHT-24,106,30),(x,y+1)),((WIDTH//2-53,70,106,30),(x,y-1))]
        for r,room in doors:
            if room in self.rooms:
                pygame.draw.rect(screen,(17,20,31),r,border_radius=8)
                pygame.draw.rect(screen,CYAN if not self.enemies else (80,85,100),r,3,border_radius=8)
        for o in self.obstacles:
            pygame.draw.rect(screen,(22,25,38),o.move(4,5),border_radius=7)
            pygame.draw.rect(screen,(75,79,98),o,border_radius=7)
            pygame.draw.rect(screen,(105,112,135),o,2,border_radius=7)
            pygame.draw.line(screen,(95,102,125),(o.x+8,o.y+8),(o.right-8,o.bottom-8),2)
        if self.current==(0,0):
            self.draw_portal(WIDTH//2,HEIGHT//2-5, CYAN,"PORTAL STARTOWY")
        if self.current==self.final_room and not self.enemies:
            self.draw_portal(WIDTH//2,HEIGHT//2,PURPLE,"NOWY LOCH")
        if self.weapon_drop:
            xw,yw=self.weapon_drop["x"],self.weapon_drop["y"]
            col=WEAPONS[self.weapon_drop["name"]]["color"]
            pygame.draw.ellipse(screen,(10,12,20),(xw-20,yw+12,40,10))
            pygame.draw.line(screen,col,(xw-14,yw+7),(xw+15,yw-8),7)
            pygame.draw.circle(screen,WHITE,(int(xw+15),int(yw-8)),4)
            if math.hypot(self.player.x-xw,self.player.y-yw)<105:
                draw_text(screen,"E - PODNIES  |  F - ZBADAJ",xw,yw-38,GOLD,SMALL,True)
        # Monety i mikstury zdrowia upuszczane przez przeciwników.
        for item in self.pickups:
            ix,iy=int(item["x"]),int(item["y"])
            if item["type"]=="coin":
                pygame.draw.circle(screen,(105,75,25),(ix,iy),9)
                pygame.draw.circle(screen,GOLD,(ix,iy),7)
                draw_text(screen,"$",ix,iy-1,(95,65,20),SMALL,True)
            else:
                pygame.draw.circle(screen,(75,25,40),(ix,iy),10)
                pygame.draw.circle(screen,RED,(ix,iy),8)
                pygame.draw.rect(screen,WHITE,(ix-2,iy-6,4,12))
                pygame.draw.rect(screen,WHITE,(ix-6,iy-2,12,4))
        for b in self.bullets: b.draw(screen)
        for e in self.enemies: e.draw(screen)
        self.player.draw(screen)

    def draw_minimap(self):
        r=pygame.Rect(WIDTH-205,82,185,155); panel(screen,r,(17,21,34),(70,85,115),10)
        draw_text(screen,"MAPA",r.centerx,r.y+15,CYAN,SMALL,True)
        cell=24; cx,cy=r.centerx,r.y+88
        visible=set(self.visited)
        for room in self.visited:
            for n in [(room[0]+1,room[1]),(room[0]-1,room[1]),(room[0],room[1]+1),(room[0],room[1]-1)]:
                if n in self.rooms: visible.add(n)
        for room in visible:
            rx=cx+room[0]*cell-cell//2; ry=cy+room[1]*cell-cell//2
            if room==self.current: color=CYAN
            elif room in self.visited: color=(100,110,130) if room not in self.cleared else (125,130,145)
            else: color=(65,69,82)  # nieodkryte, ale sąsiadujące pomieszczenie
            pygame.draw.rect(screen,color,(rx,ry,cell-4,cell-4),border_radius=4)
            if room==self.current: pygame.draw.rect(screen,WHITE,(rx,ry,cell-4,cell-4),2,border_radius=4)
            if room==self.final_room and room in self.visited:
                pygame.draw.rect(screen,PURPLE,(rx+5,ry+5,cell-14,cell-14),border_radius=3)

    def draw_hud(self):
        # HP number and bar have separate space; text never overlaps the bar.
        panel(screen,(18,14,300,52),(20,24,39),(65,75,100),9)
        draw_text(screen,f"HP {max(0,int(self.player.hp))}/{self.player.max_hp}",31,27,WHITE,FONT)
        pygame.draw.rect(screen,(80,35,45),(145,31,155,17),border_radius=6)
        pygame.draw.rect(screen,RED,(145,31,155*max(0,self.player.hp)/self.player.max_hp,17),border_radius=6)
        pygame.draw.rect(screen,(220,140,145),(145,31,155,17),1,border_radius=6)
        panel(screen,(18,HEIGHT-58,370,42),(20,24,39),(65,75,100),8)
        p=self.player; cfg=WEAPONS[p.weapon]
        draw_text(screen,f"{p.weapon}  {p.ammo}/{cfg['mag']}",31,HEIGHT-49,GOLD,FONT)
        if p.reloading>0: draw_text(screen,"PRZELADOWANIE",235,HEIGHT-47,CYAN,SMALL)
        else: draw_text(screen,"ESC - pauza",WIDTH-140,HEIGHT-35,MUTED,SMALL)
        self.draw_minimap()
        if self.message_timer>0:
            box=pygame.Rect(WIDTH//2-255,HEIGHT-112,510,38); panel(screen,box,(20,25,40),(75,95,125),8)
            draw_text(screen,self.message,box.centerx,box.centery,WHITE,SMALL,True)
        if self.enemies: draw_text(screen,f"WROGOWIE: {len(self.enemies)}",WIDTH//2,22,RED,SMALL,True)
        # Poziom, pasek doświadczenia i monety.
        draw_text(screen,f"POZIOM {self.level}",WIDTH-205,250,GOLD,SMALL)
        pygame.draw.rect(screen,(45,40,65),(WIDTH-205,270,185,10),border_radius=5)
        pygame.draw.rect(screen,PURPLE,(WIDTH-205,270,185*min(1,self.xp/self.xp_next),10),border_radius=5)
        draw_text(screen,f"XP {self.xp}/{self.xp_next}   MONETY: {self.coins}",WIDTH-205,286,WHITE,SMALL)

    def draw_background(self):
        screen.fill(BG)
        for i in range(75):
            pygame.draw.circle(screen,(35,42,61),((i*173)%WIDTH,(i*97)%HEIGHT),1+(i%2))
        pygame.draw.arc(screen,(55,70,105),(WIDTH//2-260,65,520,520),math.pi,2*math.pi,8)
        pygame.draw.circle(screen,(25,55,105),(WIDTH//2,315),115)
        pygame.draw.circle(screen,CYAN,(WIDTH//2,315),105,5)
        pygame.draw.circle(screen,(100,210,245),(WIDTH//2,315),82,2)

    def draw(self):
        mouse=pygame.mouse.get_pos()
        if self.state=="title":
            self.draw_background()
            draw_text(screen,"DUNGEON",WIDTH//2,190,CYAN,TITLE,True)
            draw_text(screen,"RUNNER",WIDTH//2,260,WHITE,BIG,True)
            draw_text(screen,"PROCEDURAL ROGUELITE",WIDTH//2,325,MUTED,FONT,True)
            button(screen,pygame.Rect(WIDTH//2-145,440,290,60),"KLIKNIJ, ABY ROZPOCZAC",mouse)
        elif self.state=="menu":
            self.draw_background()
            draw_text(screen,"DUNGEON RUNNER",WIDTH//2,145,CYAN,TITLE,True)
            for label,r in [("ROZPOCZNIJ GRE",pygame.Rect(WIDTH//2-145,330,290,54)),
                            ("WYBOR POSTACI",pygame.Rect(WIDTH//2-145,395,290,48)),
                            ("STEROWANIE",pygame.Rect(WIDTH//2-145,453,290,48)),
                            ("WYJSCIE",pygame.Rect(WIDTH//2-145,511,290,48))]: button(screen,r,label,mouse)
        elif self.state=="characters":
            self.draw_background(); draw_text(screen,"WYBOR POSTACI",WIDTH//2,100,CYAN,BIG,True)
            for i,(name,col) in enumerate(zip(CHAR_NAMES,CHAR_COLORS)):
                r=pygame.Rect(170+i*270,230,220,260); panel(screen,r,PANEL2,CYAN if i==self.selected_character else (75,85,110),14)
                # Character preview matching in-game sprite style
                px,py=r.centerx,r.y+105
                pygame.draw.ellipse(screen,(10,12,20),(px-22,py+42,44,12))
                pygame.draw.line(screen,(40,45,60),(px-7,py+20),(px-9,py+43),8)
                pygame.draw.line(screen,(40,45,60),(px+7,py+20),(px+9,py+43),8)
                pygame.draw.polygon(screen,col,[(px-17,py-12),(px+17,py-12),(px+19,py+25),(px,py+34),(px-19,py+25)])
                pygame.draw.circle(screen,(225,190,155),(px,py-25),14)
                pygame.draw.arc(screen,(35,29,36),(px-15,py-42,30,22),math.pi,2*math.pi,7)
                draw_text(screen,name,r.centerx,r.y+180,WHITE,FONT,True)
                draw_text(screen,"Te same statystyki",r.centerx,r.y+215,MUTED,SMALL,True)
            button(screen,pygame.Rect(WIDTH//2-110,535,220,48),"ZATWIERDZ",mouse)
            button(screen,pygame.Rect(25,25,130,42),"WROC",mouse)
        elif self.state=="settings":
            self.draw_background(); draw_text(screen,"STEROWANIE",WIDTH//2,65,CYAN,BIG,True)
            draw_text(screen,"Kliknij akcje, potem nacisnij nowy klawisz.",WIDTH//2,112,MUTED,SMALL,True)
            for i,name in enumerate(control_order):
                y=150+i*53; r=pygame.Rect(WIDTH//2-245,y,490,42); active=self.pending_control==name
                panel(screen,r,(48,55,78) if active else PANEL,(CYAN if active else (70,80,105)),8)
                draw_text(screen,name,r.x+18,r.centery,WHITE,FONT)
                draw_text(screen,"NACISNIJ..." if active else key_name(controls[name]),r.right-18,r.centery,GOLD if active else CYAN,FONT,True)
            button(screen,pygame.Rect(25,25,130,42),"WROC",mouse)
        elif self.state in ("game","pause","inspect","levelup"):
            self.draw_room(); self.draw_hud()
            if self.state=="levelup":
                # Gra zatrzymuje się, dopóki gracz nie wybierze jednego ulepszenia.
                ov=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA)
                ov.fill((4,6,12,205)); screen.blit(ov,(0,0))
                box=pygame.Rect(WIDTH//2-330,HEIGHT//2-190,660,380)
                panel(screen,box,(25,30,47),GOLD,16)
                draw_text(screen,"AWANS NA NOWY POZIOM!",box.centerx,box.y+55,GOLD,BIG,True)
                draw_text(screen,"Wybierz jedno ulepszenie:",box.centerx,box.y+112,WHITE,FONT,True)
                for i,(name,desc) in enumerate(self.upgrade_choices):
                    r=pygame.Rect(box.x+35,box.y+155+i*65,box.width-70,52)
                    panel(screen,r,PANEL2,CYAN,9)
                    draw_text(screen,f"{i+1}. {name}",r.x+18,r.y+7,CYAN,FONT)
                    draw_text(screen,desc,r.x+18,r.y+30,WHITE,SMALL)
            if self.state=="pause":
                ov=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA); ov.fill((4,6,12,190)); screen.blit(ov,(0,0))
                draw_text(screen,"PAUZA",WIDTH//2,170,CYAN,TITLE,True)
                for label,r in [("KONTYNUUJ",pygame.Rect(WIDTH//2-140,300,280,52)),("STEROWANIE",pygame.Rect(WIDTH//2-140,365,280,52)),("WYJDZ DO MENU",pygame.Rect(WIDTH//2-140,430,280,52))]: button(screen,r,label,mouse)
            elif self.state=="inspect" and self.weapon_drop:
                ov=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA); ov.fill((4,6,12,155)); screen.blit(ov,(0,0))
                name=self.weapon_drop["name"]; cfg=WEAPONS[name]
                box=pygame.Rect(WIDTH//2-230,HEIGHT//2-190,460,380)
                panel(screen,box,(25,30,47,225),PURPLE,15)
                draw_text(screen,"BADANIE BRONI",box.centerx,box.y+38,PURPLE,BIG,True)
                draw_text(screen,name,box.centerx,box.y+100,GOLD,FONT,True)
                stats=[("Obrażenia",f"{cfg['damage']}"),("Szybkostrzelność",f"{1/cfg['rate']:.1f} strzałów/s"),
                       ("Magazynek",f"{cfg['mag']}"),("Czas przeładowania",f"{cfg['reload']:.2f} s" if cfg["reload"] else "Nie dotyczy"),
                       ("Typ ataku",cfg["kind"]),("Pociski na strzał",cfg["count"])]
                for i,(a,b) in enumerate(stats):
                    yy=box.y+145+i*31; draw_text(screen,a,box.x+35,yy,MUTED,SMALL); draw_text(screen,b,box.right-35,yy,WHITE,SMALL,True)
                draw_text(screen,f"{key_name(controls['Interact'])} - podnieś broń     ESC - zamknij",box.centerx,box.bottom-25,CYAN,SMALL,True)
        elif self.state=="shop":
            self.draw_background()
            draw_text(screen,"SKLEP WĘDROWCA",WIDTH//2,72,GOLD,TITLE,True)
            draw_text(screen,f"Twoje monety: {self.coins}",WIDTH//2,135,CYAN,BIG,True)
            draw_text(screen,"Po tym lochu wylosowano dla Ciebie 3 oferty:",WIDTH//2,180,MUTED,FONT,True)
            for i, offer in enumerate(self.shop_offers):
                item = SHOP_CATALOG[offer["id"]]
                rect = pygame.Rect(WIDTH//2-310,220+i*105,620,88)
                border = MUTED if offer["bought"] else GOLD
                fill = (27,31,43) if offer["bought"] else PANEL2
                panel(screen,rect,fill,border,10)
                draw_text(screen,f"{i+1}. {item['name']}",rect.x+18,rect.y+12,MUTED if offer["bought"] else WHITE,FONT)
                draw_text(screen,item["desc"],rect.x+18,rect.y+44,MUTED,SMALL)
                status = "KUPIONO" if offer["bought"] else f"{item['cost']} monet"
                draw_text(screen,status,rect.right-18,rect.y+28,GREEN if offer["bought"] else CYAN, FONT, True)
            if self.shop_message:
                draw_text(screen,self.shop_message,WIDTH//2,545,WHITE,SMALL,True)
            button(screen,pygame.Rect(WIDTH//2-160,590,320,55),"WEJDŹ DO NOWEGO LOCHU",pygame.mouse.get_pos())
        elif self.state=="dead":
            self.draw_background(); draw_text(screen,"KONIEC GRY",WIDTH//2,220,RED,TITLE,True)
            button(screen,pygame.Rect(WIDTH//2-140,380,280,54),"SPROBUJ PONOWNIE",mouse)
            button(screen,pygame.Rect(WIDTH//2-140,445,280,50),"MENU GLOWNE",mouse)

    def click(self,pos):
        if self.state=="title": self.state="menu"
        elif self.state=="menu":
            if pygame.Rect(WIDTH//2-145,330,290,54).collidepoint(pos): self.new_dungeon(); self.state="game"
            elif pygame.Rect(WIDTH//2-145,395,290,48).collidepoint(pos): self.state="characters"
            elif pygame.Rect(WIDTH//2-145,453,290,48).collidepoint(pos): self.return_to_pause=False; self.state="settings"
            elif pygame.Rect(WIDTH//2-145,511,290,48).collidepoint(pos): pygame.quit(); sys.exit()
        elif self.state=="characters":
            if pygame.Rect(25,25,130,42).collidepoint(pos): self.state="menu"
            elif pygame.Rect(WIDTH//2-110,535,220,48).collidepoint(pos):
                self.player.color=CHAR_COLORS[self.selected_character]; self.state="menu"
            else:
                for i in range(3):
                    if pygame.Rect(170+i*270,230,220,260).collidepoint(pos): self.selected_character=i
        elif self.state=="settings":
            if pygame.Rect(25,25,130,42).collidepoint(pos): self.state="pause" if self.return_to_pause else "menu"
            else:
                for i,n in enumerate(control_order):
                    if pygame.Rect(WIDTH//2-245,150+i*53,490,42).collidepoint(pos): self.pending_control=n
        elif self.state=="pause":
            if pygame.Rect(WIDTH//2-140,300,280,52).collidepoint(pos): self.state="game"
            elif pygame.Rect(WIDTH//2-140,365,280,52).collidepoint(pos): self.return_to_pause=True; self.state="settings"
            elif pygame.Rect(WIDTH//2-140,430,280,52).collidepoint(pos): self.state="menu"
        elif self.state=="inspect":
            if pygame.Rect(WIDTH//2-230,HEIGHT//2-190,460,380).collidepoint(pos): self.state="game"
        elif self.state=="levelup":
            box=pygame.Rect(WIDTH//2-295,HEIGHT//2-35,590,195)
            for i,(name,desc) in enumerate(self.upgrade_choices):
                r=pygame.Rect(box.x,box.y+i*65,box.width,52)
                if r.collidepoint(pos):
                    self.apply_upgrade(name)
                    return
        elif self.state=="shop":
            for i, offer in enumerate(self.shop_offers):
                rect = pygame.Rect(WIDTH//2-310,220+i*105,620,88)
                if rect.collidepoint(pos):
                    self.buy_item(offer["id"])
                    return
            if pygame.Rect(WIDTH//2-160,590,320,55).collidepoint(pos):
                self.leave_shop()
        elif self.state=="dead":
            if pygame.Rect(WIDTH//2-140,380,280,54).collidepoint(pos): self.new_dungeon(); self.state="game"
            elif pygame.Rect(WIDTH//2-140,445,280,50).collidepoint(pos): self.state="menu"

# ============================================================
# 5. START PROGRAMU I GŁÓWNA PĘTLA
# ============================================================
async def main():
    game = Game()

    while True:
        dt = min(clock.tick(FPS)/1000, .035)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return

            if event.type == pygame.KEYDOWN:
                if game.state == "settings" and game.pending_control:
                    if event.key == pygame.K_ESCAPE:
                        game.pending_control = None
                    else:
                        old = controls[game.pending_control]
                        for n, k in controls.items():
                            if k == event.key:
                                controls[n] = old
                        controls[game.pending_control] = event.key
                        game.pending_control = None

                elif event.key == pygame.K_ESCAPE:
                    if game.state == "game":
                        game.state = "pause"
                    elif game.state == "pause":
                        game.state = "game"
                    elif game.state == "inspect":
                        game.state = "game"
                    elif game.state in ("settings", "characters"):
                        game.state = "pause" if game.return_to_pause else "menu"

                elif game.state == "levelup" and event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    choice = event.key - pygame.K_1
                    if choice < len(game.upgrade_choices):
                        game.apply_upgrade(game.upgrade_choices[choice][0])

                elif game.state == "inspect":
                    if event.key == controls["Interact"]:
                        game.open_drop(False)
                        game.state = "game"

                elif game.state == "game":
                    if event.key == controls["Interact"]:
                        game.interact()
                    elif event.key == controls["Inspect weapon"]:
                        game.inspect()
                    elif event.key == pygame.K_r and game.player.weapon != "Knife" and game.player.reloading <= 0:
                        game.player.reloading = WEAPONS[game.player.weapon]["reload"]

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                game.click(event.pos)

        if game.state == "game":
            game.update(dt)

        game.draw()
        pygame.display.flip()

        await asyncio.sleep(0)


asyncio.run(main())