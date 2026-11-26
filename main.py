
"""Prototipo de Minecraft con Python.
Características:
    - Generación procedural de terreno.
    - Colisiones.
    - Sistema de bloques voxel autonomo y generacion procedural.
    -Shading e iluminacion realista.
    -Camara en primera persona.
    -Física realista
    - Sistema de inventario.
    - Sistema de crafteo.
    - Sistema de enemigos.
    - Sistema de ítems.
    - Sistema de crafteo.
    - Sistema de enemigos.
    - Sistema de ítems.
"""

import sys
from os.path import abspath, join, dirname
import math
import direct.showbase.ShowBase as ShowBase
from direct.gui.OnscreenText import OnscreenText 
from direct.interval.IntervalGlobal import( Sequence,
Parallel, Func, Wait )
from panda3d.core import (AmbientLight, DirectionLight, VBase4,
WindowProperties, CollisionTraverseNode, CollisionTraverser,
CollisionHandlerQueue,
CollisionSphere, CollisionNode, CollisionRay, BitMask32,
CollisionHandlerPusher,
BitMask32, LineSegs, TextNode, NodePath, Texture, Fog, Vec3, Vec4, 
VBase4, CollisionHandlerEvent, Geom, GeomVertexData, GeomNode,
GeomVertexFormat, GeomVertexData, GeomVertexWriter, Point3, 
CollisionBox)

#Constantes del juego 
COLLIDE_MASK_BLOCK = BitMask32.bit(1)
REACH_DISTANCE = 6.0
PLAYER_HEIGHT = 1.8
PLAYER_EYE_HEIGHT = 1.6
PLAYER_RADIUS = 0.35
MOVE_SPEED = 5
FLY_SPEED = 10
GRAVITY = 26
JUMP_FORCE = 8.8

#Definicion de tipos de bloque y paleta de colores RGBA por cara (Top, Side, Bottom)
BLOCK_TYPES =  {
    1: {
        "name": "Hierba",
        "colors": {
            "top": (0.35, 0.72, 0.22, 1.0),
            "bottom": (0.45, 0.30, 0.16, 1.0),
            "front": (0.45, 0.32, 0.18, 1.0),
            "back": (0.45, 0.32, 0.18, 1.0),
            "left": (0.45, 0.32, 0.18, 1.0),
            "right": (0.45, 0.32, 0.18, 1.0),
        },
    },
    2: {
        "name": "Tierra",
        "colors": {
            "top": (0.48, 0.33, 0.18, 1.0),
            "bottom": (0.48, 0.33, 0.18, 1.0),
            "front": (0.48, 0.33, 0.18, 1.0),
            "back": (0.48, 0.33, 0.18, 1.0),
            "left": (0.48, 0.33, 0.18, 1.0),
            "right": (0.48, 0.33, 0.18, 1.0),
        },
    },
    3: {
        "name": "Piedra",
        "colors": {
            "top": (0.58, 0.58, 0.58, 1.0),
            "bottom": (0.58, 0.58, 0.58, 1.0),
            "front": (0.55, 0.55, 0.55, 1.0),
            "back": (0.55, 0.55, 0.55, 1.0),
            "left": (0.55, 0.55, 0.55, 1.0),
            "right": (0.55, 0.55, 0.55, 1.0),
        },
    },
    4: {
        "name": "Madera",
        "colors": {
            "top": (0.65, 0.50, 0.32, 1.0),
            "bottom": (0.65, 0.50, 0.32, 1.0),
            "front": (0.42, 0.28, 0.15, 1.0),
            "back": (0.42, 0.28, 0.15, 1.0),
            "left": (0.42, 0.28, 0.15, 1.0),
            "right": (0.42, 0.28, 0.15, 1.0),
        },
    },
    5: {
        "name": "Hojas",
        "colors": {
            "top": (0.18, 0.55, 0.18, 1.0),
            "bottom": (0.15, 0.48, 0.15, 1.0),
            "front": (0.16, 0.52, 0.16, 1.0),
            "back": (0.16, 0.52, 0.16, 1.0),
            "left": (0.16, 0.52, 0.16, 1.0),
            "right": (0.16, 0.52, 0.16, 1.0),
        },
    },
    6: {
        "name": "Arena",
        "colors": {
            "top": (0.88, 0.82, 0.58, 1.0),
            "bottom": (0.88, 0.82, 0.58, 1.0),
            "front": (0.85, 0.79, 0.55, 1.0),
            "back": (0.85, 0.79, 0.55, 1.0),
            "left": (0.85, 0.79, 0.55, 1.0),
            "right": (0.85, 0.79, 0.55, 1.0),
        },
    },
    7: {
        "name": "Ladrillo",
        "colors": {
            "top": (0.72, 0.32, 0.24, 1.0),
            "bottom": (0.72, 0.32, 0.24, 1.0),
            "front": (0.68, 0.28, 0.20, 1.0),
            "back": (0.68, 0.28, 0.20, 1.0),
            "left": (0.68, 0.28, 0.20, 1.0),
            "right": (0.68, 0.28, 0.20, 1.0),
        },
    },
}


#Parametros de generacion procedural del mundo
WORLD_SIZE = 16
#Generador procedural de geometria de cubos
def build_cube_node(face_colors):
    """
    Construye un GeomNode procedural con las 6 caras de un cubo de 1x1x1 unidad
    centrado en (0, 0, 0) con normales orientadas hacia afuera y colores por cara.
    """
    s = 0.5
    vformat = GeomVertexFormat.getV3n3c4()
    vdata = GeomVertexData("cube_vdata", vformat, Geom.UHStatic)

    vertex_writer = GeomVertexWriter(vdata, "vertex")
    normal_writer = GeomVertexWriter(vdata, "normal")
    color_writer = GeomVertexWriter(vdata, "color")

    # Definición de las 6 caras: normal, vértices (orden antihorario visto desde el exterior)
    faces = [
        # Cara Superior (+Z)
        ("top", (0, 0, 1), [(-s, -s, s), (s, -s, s), (s, s, s), (-s, s, s)]),
        # Cara Inferior (-Z)
        ("bottom", (0, 0, -1), [(-s, s, -s), (s, s, -s), (s, -s, -s), (-s, -s, -s)]),
        # Cara Frontal (+Y en Panda3D)
        ("front", (0, 1, 0), [(s, s, -s), (-s, s, -s), (-s, s, s), (s, s, s)]),
        # Cara Trasera (-Y)
        ("back", (0, -1, 0), [(-s, -s, -s), (s, -s, -s), (s, -s, s), (-s, -s, s)]),
        # Cara Derecha (+X)
        ("right", (1, 0, 0), [(s, -s, -s), (s, s, -s), (s, s, s), (s, -s, s)]),
        # Cara Izquierda (-X)
        ("left", (-1, 0, 0), [(-s, s, -s), (-s, -s, -s), (-s, -s, s), (-s, s, s)]),
    ]
    triangles = GeomTriangles(Geom.UHStatic)
    start_index = 0
    for face_name, normal, verts in faces:
        c = face_colors.get(face_name, face_colors["top"])

        # Agregar los 4 vértices de la cara
        for v in verts:
            vertex_writer.addData3f(v)
            normal_writer.addData3f(normal)
            color_writer.addData4f(c)

        # Dos triángulos por cara: (0,1,2) y (0,2,3)
        triangles.addVertices(start_index, start_index + 1, start_index + 2)
        triangles.addVertices(start_index, start_index + 2, start_index + 3)

        start_index += 4
    # Crear geometría
    geom = Geom(vdata)
    geom.addPrimitive(triangles)

    node = GeomNode('cube')
    node.addGeom(geom)

    return node


class MinecraftApp(ShowBase):
    def __init__(self):
        ShowBase.__init__(self)
        #Configuraciones de ventana
        props = WindowProperties()
        props.set_fullscreen(True)
        props.setTitle("Minecraft-Panda3D")
        props.setSize(1920, 1080)
        self.win.request_properties(props)
        self.disable_mouse()

        #Color de fondo (CIelo nocturno brillante)
        self.set_background_color(0.53, 0.81, 0.98)
        self.set_frame_rate_meter(True)

        #configuracion de iluminacion y ambiente
        
        self.setup_lighting()

        #Estructuras de datos para el mundo Voxel
        self.world = {} #diccionario [x,y,z] -> block_type_id
        self.block_templates = {} #diccionario para almacenar los geomNode de cada tipo de bloque

        self.init_block_templates()

        #seleccion del bloque actual
        self.current_block_type = 1

        # Estado del jugador
        self.player_pos = Point3(0, 0, 2)
        self.player_velocity = Point3(0, 0, 0)
        self.is_on_ground = False
        self.is_flying = False

        # Configuración del movimiento
        self.key_map = {
            "w": False,
            "a": False,
            "s": False,
            "d": False,
            "space": False,
            "shift": False,
            "left_click": False,
            "right_click": False,
        }
        
        # Crear la estructura de nodos del jugador
        self.player_yaw_node = self.render.attach_new_node("player_yaw")

        # Orientacion de la camara
        self.cam_h = 0.0
        self.cam_p = -10
        self.mouse_sensitivity = 0.1
        self.mouse_locked = True
        
        # Configurar Raycasting para selección y modificación de bloques
        self.setup_picker_ray()

        # Crear caja de alambre para resaltar el bloque apuntado
        self.selection_box = self.create_selection_box()
        self.targeted_block = None
        self.targeted_normal = None

        # Inicializar Interfaz (HUD)
        self.setup_hud()

        # Configuración de Controles de Entrada (Teclado y Ratón)
        self.setup_controls()

        # Generar terreno procedural inicial
        self.generate_world()

        # Bloquear y ocultar ratón inicialmente
        self.set_mouse_lock(True)

        # Añadir tarea de actualización por cuadro (Game Loop)
        self.taskMgr.add(self.update, "game_update_task")

    def setup_lighting(self):
        # Luz Solar Direccional (sombras y contrastes vivos)
        sun_light = DirectionalLight("sun_light")
        sun_light.setColor(Vec4(0.85, 0.85, 0.80, 1.0))
        sun_np = self.render.attachNewNode(sun_light)
        sun_np.setHpr(-50, -55, 0)
        self.render.setLight(sun_np)

        # Luz Ambiental para rellenar las sombras
        amb_light = AmbientLight("amb_light")
        amb_light.setColor(Vec4(0.35, 0.35, 0.38, 1.0))
        amb_np = self.render.attachNewNode(amb_light)
        self.render.setLight(amb_np)

        # Niebla suave atmosférica que añade profundidad
        fog = Fog("world_fog")
        fog.setColor(0.53, 0.81, 0.98)
        fog.setExpDensity(0.015)
        self.render.setFog(fog)

    def init_block_templates(self):
        for block_id, data in BLOCK_TYPES.items():
            geom_node = build_cube_node(data["colors"])
            np = NodePath(geom_node)
            self.block_templates[block_id] = np
    
    
        
        





if __name__ == "__main__":
    app = MinecraftApp()
    app.run()