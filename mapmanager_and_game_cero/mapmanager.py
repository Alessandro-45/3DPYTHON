import builtins
import pickle


class Mapmanager:
    def __init__(self):
        self.model = 'block.egg'
        self.texture = 'block.png'

        self.level = 0

        self.colors = [
            (0.2, 0.2, 0.35, 1),
            (0.5, 0.35, 0.35, 1),
            (0.35, 0.35, 2.35, 1),
            (0.35, 0.5, 0.35, 1)
        ]
        self.startNew()

    def startNew(self):
        self.land = builtins.render.attachNewNode('Land')

    def getColor(self, z):
        if z < len(self.colors):
            return self.colors[z]
        return self.colors[len(self.colors) - 1]

    def addBlock(self, position):
        block = builtins.loader.loadModel(self.model)
        block.setTexture(builtins.loader.loadTexture(self.texture))
        block.setPos(position)
        block.setColor(self.getColor(int(position[2])))
        block.setTag('at', str(position))
        block.reparentTo(self.land)
        return block

    def clear(self):
        self.land.removeNode()
        self.startNew()

    def loadLand(self, filename):
        self.clear()
        with open(filename, 'r', encoding='utf-8') as file:
            y = 0
            x = 0
            for line in file:
                x = 0
                heights = line.split()
                for height_text in heights:
                    height = int(height_text)
                    for z in range(height + 1):
                        self.addBlock((x, y, z))
                    x += 1
                y += 1
        return x, y

    def findBlocks(self, pos):
        return self.land.findAllMatches('=at=' + str(pos))

    def isEmpty(self, pos):
        blocks = self.findBlocks(pos)
        return not blocks

    def findHighestEmpty(self, pos):
        x, y, z = pos
        z = max(1, z)
        while not self.isEmpty((x, y, z)):
            z += 1
        return (x, y, z)

    def delBlock(self, position):
        blocks = self.findBlocks(position)
        for block in blocks:
            block.removeNode()

    def delBlockFrom(self, position):
        x, y, z = self.findHighestEmpty(position)
        target = (x, y, z - 1)
        for block in self.findBlocks(target):
            block.removeNode()

    def buildBlock(self, pos):
        x, y, z = pos
        new = self.findHighestEmpty(pos)
        if new[2] <= z + 1:
            self.addBlock(new)

    def saveMap(self):
        blocks = self.land.getChildren()
        with open('my_map.dat', 'wb') as fout:
            pickle.dump(len(blocks), fout)

            for block in blocks:
                x, y, z = block.getPos()
                pos = (int(x), int(y), int(z))
                pickle.dump(pos, fout)

    def loadMap(self):
        self.clear()

        with open('my_map.dat', 'rb') as fin:
            length = pickle.load(fin)

            for i in range(length):
                pos = pickle.load(fin)
                self.addBlock(pos)






