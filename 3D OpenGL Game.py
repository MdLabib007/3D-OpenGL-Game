from math import sin, cos, radians, sqrt
import random
import time

from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *


#const
WIN_W, WIN_H = 1000, 800
ASPECT = WIN_W / WIN_H
GRID = 1200
FOVY = 70
NEAR, FAR = 0.1, 3000.0

#player const
PLAYER_TURN_SPEED = 120.0
PLAYER_RADIUS = 25.0

#enemy const
ENEMY_RADIUS = 25.0
ENEMY_SHOOT_INTERVAL = 2.0   
ENEMY_BULLET_SPEED = 400.0   

#collectable const
BOULDER_RADIUS = 35.0
TREASURE_RADIUS = 25.0
FRUIT_RADIUS = 20.0
BULLET_SPEED = 700.0
BULLET_RADIUS = 8.0
BULLET_LIFETIME = 3.0
TREASURES_PER_LEVEL = 5

#safe zone const
SAFE_SPHERE_RADIUS = 150.0
SAFE_SPHERE_DURATION = 5.0

INITIAL_LIVES = 5

#grass const
GRASS_TUFTS = 180
GRASS_MAX_HEIGHT = 30.0

#walls const
WALL_HEIGHT = 250.0

#cam const
camera_pos = [0.0, -600.0, 900.0]
camera_target = [0.0, 0.0, 0.0]

#player stats
player = {"x": 0.0, "y": 0.0, "angle": 0.0, "speed": 240.0, "lives": INITIAL_LIVES}

#game stats
game = {"running": True, "level": 1, "score": 0, "treasures_collected_this_level": 0,
        "total_treasures_collected": 0, "last_time": None, "safe_sphere_until": 0.0}

#necessary lists
enemies = []
boulders = []
treasures = []
fruits = []
bullets = []
enemy_bullets = []
grass_positions = []

#helpers
def clamp(value, low, high):
    return max(low, min(high, value))

def distance(x1, y1, x2, y2):
    dx, dy = x1 - x2, y1 - y2
    return sqrt(dx**2 + dy**2)

def now():
    return time.time()


#spawns
#enemy
def spawn_enemies(n):
    out = []
    half = GRID / 2

    for p in range(n):
        x = random.uniform(half - 250, half - 120)
        y = random.uniform(-half + 150, half - 150)
        out.append({"x": x, "y": y, "alive": True, "last_shot": 0.0, "shoot_interval": random.uniform(1.5, 3.0)})

    return out

#boulder
def spawn_boulders(n):
    out = []
    half = GRID / 2

    x_min = -half + 200
    x_max =  half - 200
    y_min = -half + 50
    y_max =  half - 50

    for p in range(n):
        axis = random.choice(["x", "y"])
        speed = random.uniform(90, 140)
        dir_sign = random.choice([-1.0, 1.0])

        if axis == "x":
            y = random.uniform(-GRID/4, GRID/4)
            x = random.uniform(x_min, x_max)
            out.append({"axis": "x", "x": x, "y": y, "min": x_min, "max": x_max, "speed": speed, "dir": dir_sign})
        
        else:
            x = random.uniform(-GRID/4, GRID/4)
            y = random.uniform(y_min, y_max)
            out.append({"axis": "y", "x": x, "y": y, "min": y_min, "max": y_max, "speed": speed, "dir": dir_sign})
    
    return out

#treasure
def spawn_treasures(n):
    out = []
    for p in range(n):
        x = random.uniform(-GRID/2 + 200, GRID/2 - 200)
        y = random.uniform(-GRID/2 + 50, GRID/2 - 50)
        out.append({"x": x, "y": y, "collected": False})
    return out

#fruit
def spawn_fruits(n):
    out = []
    for p in range(n):
        x = random.uniform(-GRID/2 + 200, GRID/2 - 200)
        y = random.uniform(-GRID/2 + 50, GRID/2 - 50)
        out.append({"x": x, "y": y, "collected": False})
    return out

#reset
def reset_level():
    global enemies, boulders, treasures, fruits, grass_positions, enemy_bullets

    player["x"] = -GRID/2 + 120
    player["y"] = 0.0
    player["angle"] = 0.0

    enemies = spawn_enemies(5)
    boulders = spawn_boulders(5)
    treasures = spawn_treasures(TREASURES_PER_LEVEL)
    fruits = spawn_fruits(1)
    enemy_bullets.clear()

    grass_positions = []
    for p in range(GRASS_TUFTS):
        x = random.uniform(-GRID/2, GRID/2)
        y = random.uniform(-GRID/2, GRID/2)
        h = random.uniform(6.0, GRASS_MAX_HEIGHT)
        grass_positions.append((x, y, h))

    game["treasures_collected_this_level"] = 0

#full restart
def full_restart():
    player.update({"x": -GRID/2 + 120, "y": 0.0, "angle": 0.0, "speed": 240.0, "lives": INITIAL_LIVES})
    game.update({"running": True, "level": 1, "score": 0, "treasures_collected_this_level": 0,
                 "total_treasures_collected": 0, "safe_sphere_until": 0.0})
    bullets.clear()
    enemy_bullets.clear()
    reset_level()


#boulder movement
def update_boulder_positions(dt):
    for b in boulders:
        if b["axis"] == "x":
            b["x"] += b["dir"] * b["speed"] * dt
            if b["x"] > b["max"]:
                b["x"] = b["max"]
                b["dir"] = -1.0
            elif b["x"] < b["min"]:
                b["x"] = b["min"]
                b["dir"] = 1.0
        else:
            b["y"] += b["dir"] * b["speed"] * dt
            if b["y"] > b["max"]:
                b["y"] = b["max"]
                b["dir"] = -1.0
            elif b["y"] < b["min"]:
                b["y"] = b["min"]
                b["dir"] = 1.0


#drawings(environment)
#text
def draw_text(x, y, text, font=GLUT_BITMAP_HELVETICA_18):
    glColor3f(1, 1, 1)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, WIN_W, 0, WIN_H)

    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(font, ord(ch))

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

#floor
def draw_muddy_floor():
    glPushMatrix()
    glColor3f(0.37, 0.25, 0.15)
    glBegin(GL_QUADS)
    glVertex3f(-GRID/2, -GRID/2, 0)
    glVertex3f( GRID/2, -GRID/2, 0)
    glVertex3f( GRID/2,  GRID/2, 0)
    glVertex3f(-GRID/2,  GRID/2, 0)
    glEnd()
    glPopMatrix()

#grass
def draw_grass_tufts():
    glPushMatrix()
    glLineWidth(2.0)
    for (x, y, h) in grass_positions:
        glPushMatrix()
        glTranslatef(x, y, 0.5)
        glColor3f(0.12, 0.55, 0.12)
        glBegin(GL_LINES)
        glVertex3f(0, 0, 0)
        glVertex3f(0, 0, h)
        glEnd()
        glPopMatrix()
    glPopMatrix()


#drawings(entities)
def draw_player():
    glPushMatrix()
    glTranslatef(player["x"], player["y"], 25.0)
    glRotatef(player["angle"], 0, 0, 1)
    #body
    glColor3f(0.2, 0.8, 1.0)
    glutSolidCube(40)
    #hand
    glTranslatef(25, 0, 0)
    glColor3f(1.0, 0.9, 0.2)
    glutSolidCone(10, 25, 8, 2)
    glPopMatrix()

    #safe sphere
    if game["safe_sphere_until"] > now():
        glPushMatrix()
        glTranslatef(player["x"], player["y"], 2.0)
        glColor3f(0.6, 1.0, 0.6)
        gluSphere(gluNewQuadric(), SAFE_SPHERE_RADIUS, 24, 16)
        glPopMatrix()

def draw_enemy(e):
    if not e["alive"]:
        return
    glPushMatrix()
    glTranslatef(e["x"], e["y"], 25.0)
    glColor3f(1.0, 0.3, 0.3)
    glutSolidCube(40)
    
    #hand
    glRotatef(180, 0, 0, 1)
    glTranslatef(25, 0, 0)
    glColor3f(0.8, 0.2, 0.2)
    glutSolidCone(8, 20, 6, 2)
    glPopMatrix()

def draw_boulder(b, t):
    x, y = b["x"], b["y"]
    glPushMatrix()
    glTranslatef(x, y, BOULDER_RADIUS)
    glColor3f(0.4, 0.4, 0.45)

    s = BOULDER_RADIUS
    glScalef(s, s, s)

    gluSphere(gluNewQuadric(), 1.5, 16, 12)
    glPopMatrix()

def draw_treasure(tr, t):
    if tr["collected"]:
        return
    pulse = 1.0 + 0.3 * sin(3 * t) 
    glPushMatrix()
    glTranslatef(tr["x"], tr["y"], 30.0)
    glScalef(30.0 * pulse, 30.0 * pulse, 30.0 * pulse)
    glColor3f(1.0, 0.84, 0.0)
    gluCylinder(gluNewQuadric(), 1, 1, 3, 5, 5)
    glPopMatrix()

def draw_fruit(fr, t):
    if fr["collected"]:
        return
    glPushMatrix()
    glTranslatef(fr["x"], fr["y"], 25.0)
    glColor3f(0.4, 1.0, 0.4)
    gluSphere(gluNewQuadric(), FRUIT_RADIUS, 16, 12)
    glPopMatrix()

def draw_bullet(b):
    glPushMatrix()
    glTranslatef(b["x"], b["y"], 20.0)
    glColor3f(1.0, 1.0, 0.2)
    gluSphere(gluNewQuadric(), BULLET_RADIUS, 10, 8)
    glPopMatrix()

def draw_enemy_bullet(b):
    glPushMatrix()
    glTranslatef(b["x"], b["y"], 20.0)
    glColor3f(1.0, 0.2, 0.2)
    gluSphere(gluNewQuadric(), BULLET_RADIUS, 10, 8)
    glPopMatrix()


#input handling/logics
keys_down = set()

def handle_input(dt):
    if not game["running"]:
        return
    if b'a' in keys_down:
        player["angle"] += PLAYER_TURN_SPEED * dt
    if b'd' in keys_down:
        player["angle"] -= PLAYER_TURN_SPEED * dt

    forward = 0.0
    if b'w' in keys_down:
        forward += 1.0
    if b's' in keys_down:
        forward -= 1.0

    if forward != 0.0:
        theta = radians(player["angle"])
        dx = cos(theta) * player["speed"] * dt * forward
        dy = sin(theta) * player["speed"] * dt * forward
        player["x"] = clamp(player["x"] + dx, -GRID/2+40, GRID/2-40)
        player["y"] = clamp(player["y"] + dy, -GRID/2+40, GRID/2-40)

def update_enemies(dt):
    current_time = now()
    
    for e in enemies:
        if not e["alive"]:
            continue
        
        if current_time - e["last_shot"] >= e["shoot_interval"]:
            dx = player["x"] - e["x"]
            dy = player["y"] - e["y"]
            dist = sqrt(dx*dx + dy*dy)
            vx, vy = dx/dist, dy/dist
            
            enemy_bullets.append({"x": e["x"] + vx * 30.0, "y": e["y"] + vy * 30.0, "vx": vx,
                "vy": vy})
            
            e["last_shot"] = current_time

def update_bullets(dt):
    rem = []
    for b in bullets:
        b["x"] += b["vx"] * BULLET_SPEED * dt
        b["y"] += b["vy"] * BULLET_SPEED * dt

        if abs(b["x"]) <= GRID / 2 and abs(b["y"]) <= GRID / 2:
            rem.append(b)

    bullets[:] = rem


def update_enemy_bullets(dt):
    rem = []
    for b in enemy_bullets:
        b["x"] += b["vx"] * ENEMY_BULLET_SPEED * dt
        b["y"] += b["vy"] * ENEMY_BULLET_SPEED * dt

        if abs(b["x"]) <= GRID / 2 and abs(b["y"]) <= GRID / 2:
            rem.append(b)

    enemy_bullets[:] = rem


def try_player_damage():
    if game["safe_sphere_until"] > now():
        return
    if not game["running"]:
        return
    player["lives"] -= 1
    if player["lives"] <= 0:
        game["running"] = False

def collisions_and_pickups():
    for b in boulders:
        if distance(player["x"], player["y"], b["x"], b["y"]) < (PLAYER_RADIUS + BOULDER_RADIUS):
            player["lives"] = 0
            game["running"] = False
            return

    for b in enemy_bullets:
        if distance(player["x"], player["y"], b["x"], b["y"]) < (PLAYER_RADIUS + BULLET_RADIUS):
            enemy_bullets.remove(b)
            try_player_damage()

    if game["safe_sphere_until"] > now():
        for e in enemies:
            if e["alive"] and distance(player["x"], player["y"], e["x"], e["y"]) < SAFE_SPHERE_RADIUS:
                e["alive"] = False
                game["score"] += 10

    for b in bullets:
        for e in enemies:
            if not e["alive"]:
                continue
            if distance(b["x"], b["y"], e["x"], e["y"]) < (BULLET_RADIUS + ENEMY_RADIUS):
                e["alive"] = False
                bullets.remove(b)
                game["score"] += 10
                break

    for tr in treasures:
        if not tr["collected"] and distance(player["x"], player["y"], tr["x"], tr["y"]) < (PLAYER_RADIUS + TREASURE_RADIUS):
            tr["collected"] = True
            game["treasures_collected_this_level"] += 1
            game["total_treasures_collected"] += 1
            game["score"] += 50

    for fr in fruits:
        if not fr["collected"] and distance(player["x"], player["y"], fr["x"], fr["y"]) < (PLAYER_RADIUS + FRUIT_RADIUS):
            fr["collected"] = True
            game["safe_sphere_until"] = now() + SAFE_SPHERE_DURATION

def check_level_complete():
    if game["treasures_collected_this_level"] >= TREASURES_PER_LEVEL:
        game["level"] += 1
        reset_level()


#callbacks
def keyboardListener(key, x, y):
    if key in (b'w', b's', b'a', b'd'):
        keys_down.add(key)

    if key == b'r':
        full_restart()

def keyboardUpListener(key, x, y):
    if key in keys_down:
        keys_down.remove(key)

def specialKeyListener(key, x, y):
    if key == GLUT_KEY_LEFT:
        camera_pos[0] -= 20
    if key == GLUT_KEY_RIGHT:
        camera_pos[0] += 20
    if key == GLUT_KEY_UP:
        camera_pos[2] += 20
    if key == GLUT_KEY_DOWN:
        camera_pos[2] = max(200, camera_pos[2] - 20)

def mouseListener(button, state, x, y):
    if button == GLUT_LEFT_BUTTON and state == GLUT_DOWN and game["running"]:
        theta = radians(player["angle"])
        vx, vy = cos(theta), sin(theta)
        bullets.append({"x": player["x"] + vx * 30.0, "y": player["y"] + vy * 30.0,
            "vx": vx, "vy": vy})

def setupCamera():
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(FOVY, ASPECT, NEAR, FAR)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    gluLookAt(camera_pos[0], camera_pos[1], camera_pos[2],
              camera_target[0], camera_target[1], camera_target[2],
              0, 0, 1)

def draw_HUD():
    draw_text(10, WIN_H - 30, f"Lives: {player['lives']}   Score: {game['score']}   Level: {game['level']}   Treasures: {game['treasures_collected_this_level']}/{TREASURES_PER_LEVEL}")
    if not game["running"]:
        draw_text(WIN_W//2 - 120, WIN_H//2, "GAME OVER - Press R to Restart")

def showScreen():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

    setupCamera()
    t = time.time() - now()

    draw_muddy_floor()
    draw_grass_tufts()

    for b in boulders:
        draw_boulder(b, t)

    for tr in treasures:
        draw_treasure(tr, t)

    for fr in fruits:
        draw_fruit(fr, t)

    for e in enemies:
        draw_enemy(e)

    for b in bullets:
        draw_bullet(b)

    for b in enemy_bullets:
        draw_enemy_bullet(b)

    draw_player()

    draw_HUD()

    glutSwapBuffers()

def update():
    if game["last_time"] is None:
        game["last_time"] = now()
        glutPostRedisplay()
        return
    
    t = now()
    dt = clamp(t - game["last_time"], 0.0, 0.05)
    game["last_time"] = t

    update_boulder_positions(dt)

    handle_input(dt)
    if game["running"]:
        update_enemies(dt)
        update_bullets(dt)
        update_enemy_bullets(dt) 
        collisions_and_pickups()
        check_level_complete()

    glutPostRedisplay()

def main():
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(WIN_W, WIN_H)
    glutInitWindowPosition(50, 50)
    glutCreateWindow(b"3D Treasure Hunt Adventure")

    full_restart()

    glutDisplayFunc(showScreen)
    glutIdleFunc(update)
    glutKeyboardFunc(keyboardListener)
    glutKeyboardUpFunc(keyboardUpListener)
    glutSpecialFunc(specialKeyListener)
    glutMouseFunc(mouseListener)

    glutMainLoop()

if __name__ == "__main__":
    main()