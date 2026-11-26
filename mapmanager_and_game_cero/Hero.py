import builtins

key_switch_camera = 'c' # la cámara está ligada al héroe o no
key_switch_mode = 'z' # puede atravesar obstáculos o no


key_forward = 'w' # avanzar (la dirección a la que apunta la cámara)
key_back = 's' # retroceder
key_left = 'a' # caminar a la izquierda (de lado a la cámara)
key_right = 'd' # caminar a la derecha
key_up = 'e' # subir
key_down = 'q' # bajar


key_turn_left = 'n' # girar la cámara a la derecha (y el mundo a la izquierda)
key_turn_right = 'm' # girar la cámara a la izquierda (y el mundo a la derecha)


key_build = 'b' # construir un bloque frente a ti
key_destroy = 'v' # destruir el bloque frente a ti


key_savemap = 'k'
key_loadmap = 'l'


class Hero:
    def __init__(self, pos, land):
        self.land = land
        self.mode = True # modo para atravesar todo
        self.hero = builtins.loader.loadModel('smiley')
        self.hero.setColor(1, 0.5, 0)
        self.hero.setScale(0.3)
        self.hero.setH(180)
        self.hero.setPos(pos)
        self.hero.reparentTo(builtins.render)
        self.cameraBind()
        self.accept_events()

    def cameraBind(self):
        builtins.base.disableMouse()
        builtins.base.camera.setH(180)
        builtins.base.camera.reparentTo(self.hero)
        builtins.base.camera.setPos(0, 0, 1.5)
        self.cameraOn = True

    def cameraUp(self):
        pos = self.hero.getPos()
        builtins.base.mouseInterfaceNode.setPos(-pos[0], -pos[1], -pos[2]-3)
        builtins.base.camera.reparentTo(builtins.render)
        builtins.base.enableMouse()
        self.cameraOn = False

    def changeView(self):
        if self.cameraOn:
            self.cameraUp()
        else:
            self.cameraBind()

    def turn_left(self):
        self.hero.setH((self.hero.getH() + 5) % 360)

    def turn_right(self):
        self.hero.setH((self.hero.getH() - 5) % 360)

    def look_at(self, angle):
        '''devuelve las coordenadas a las que se desplaza el héroe en el punto (x, y)
        si caminan hacia un ángulo'''

        x_from = round(self.hero.getX())
        y_from = round(self.hero.getY())
        z_from = round(self.hero.getZ())
        dx, dy = self.check_dir(angle)
        x_to = x_from + dx
        y_to = y_from + dy

        return x_to, y_to, z_from

    def just_move(self, angle):
        '''se mueve a las coordenadas deseadas en cualquier caso'''
        pos = self.look_at(angle)
        self.hero.setPos(pos)

    def move_to(self, angle):
        if self.mode:
            self.just_move(angle)
        else:
            self.try_move(angle)

    def check_dir(self, angle):
        if angle >= 0 and angle <= 20:
            return (0, -1)
        elif angle <= 65:
            return (1, -1)
        elif angle <= 110:
            return (1, 0)
        elif angle <= 155:
            return (1, 1)
        elif angle <= 200:
            return (0, 1)
        elif angle <= 245:
            return (-1, 1)
        elif angle <= 290:
            return (-1, 0)
        elif angle <= 335:
            return (-1, -1)
        else:
            return (0, -1)

    def forward(self):
        angle = self.hero.getH() % 360
        self.move_to(angle)

    def back(self):
        angle = (self.hero.getH() + 180) % 360
        self.move_to(angle)

    def left(self):
        angle = (self.hero.getH() + 90) % 360
        self.move_to(angle)

    def right(self):
        angle = (self.hero.getH() + 270) % 360
        self.move_to(angle)

    def changeMode(self):
        self.mode = not self.mode

    def try_move(self, angle):
        pos = self.look_at(angle)
        if self.land.isEmpty(pos):
            self.hero.setPos(pos)

    def up(self):
        if self.mode:
            self.hero.setZ(self.hero.getZ() + 1)

    def down(self):
        if self.mode and self.hero.getZ() > 1:
            self.hero.setZ(self.hero.getZ() - 1)

    def build(self):
        angle = self.hero.getH() % 360
        pos = self.look_at(angle)
        if self.mode:
            self.land.addBlock(pos)
        else:
            self.land.buildBlock(pos)

    def destroy(self):
        angle = self.hero.getH() % 360
        pos = self.look_at(angle)
        if self.mode:
            self.land.delBlock(pos)
        else:
            self.land.delBlockFrom(pos)

    def accept_events(self):
        builtins.base.accept(key_switch_camera, self.changeView)
        builtins.base.accept(key_switch_mode, self.changeMode)

        builtins.base.accept(key_forward, self.forward)
        builtins.base.accept(key_back, self.back)
        builtins.base.accept(key_left, self.left)
        builtins.base.accept(key_right, self.right)
        builtins.base.accept(key_up, self.up)
        builtins.base.accept(key_down, self.down)

        builtins.base.accept(key_turn_left, self.turn_left)
        builtins.base.accept(key_turn_right, self.turn_right)

        builtins.base.accept(key_build, self.build)
        builtins.base.accept(key_destroy, self.destroy)

        builtins.base.accept(key_savemap, self.land.saveMap)
        builtins.base.accept(key_loadmap, self.land.loadMap)







