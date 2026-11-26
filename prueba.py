"""
Minecraft Prototype in Python with Panda3D
===========================================
Prototipo interactivo tipo Minecraft estilo voxel desarrollado con Python y Panda3D.

Características:
- Generación procedural de mundo con relieve (colinas, árboles con tronco y hojas).
- Sistema de bloques voxel autónomo con geometría procedural 3D (sin necesidad de modelos externos).
- Shading e iluminación realista (Luz Solar Direccional + Luz Ambiental + Niebla atmosférica).
- Cámara en primera persona (FPS) con captura de ratón fluida y sensibilidad configurable.
- Física de jugador: Gravedad, salto y detección de colisiones con bloques.
- Modo Vuelo (F) para explorar y construir libremente.
- Raycasting interactivo:
  * Resaltado tipo Minecraft (caja de alambre) sobre el bloque apuntado.
  * Clic Izquierdo: Destruir bloque.
  * Clic Derecho: Colocar bloque en la cara apuntada.
- Hotbar con selección de bloques (Teclas 1 al 7 o rueda del ratón):
  Hierba, Tierra, Piedra, Madera, Hojas, Arena, Ladrillo.
- Interfaz gráfica (HUD) con punto de mira (+), selector de bloques y telemetría en tiempo real.
- Control de cursor (ESC) para pausar/liberar el puntero.
"""

import math
import sys
from direct.showbase.ShowBase import ShowBase
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import (
    WindowProperties,
    AmbientLight,
    DirectionalLight,
    Fog,
    Vec3,
    Vec4,
    Point3,
    NodePath,
    Geom,
    GeomNode,
    GeomTriangles,
    GeomVertexFormat,
    GeomVertexData,
    GeomVertexWriter,
    CollisionTraverser,
    CollisionHandlerQueue,
    CollisionNode,
    CollisionRay,
    CollisionBox,
    BitMask32,
    LineSegs,
    TextNode,
)

# -----------------------------------------------------------------------------
# Constantes y Parámetros del Juego
# -----------------------------------------------------------------------------
COLLIDE_MASK_BLOCK = BitMask32.bit(1)
REACH_DISTANCE = 6.0
PLAYER_HEIGHT = 1.75
PLAYER_EYE_HEIGHT = 1.60
PLAYER_RADIUS = 0.35
MOVE_SPEED = 7.0
FLY_SPEED = 12.0
GRAVITY = 26.0
JUMP_FORCE = 8.8

# Definición de tipos de bloques y paleta de colores RGBA por cara
BLOCK_TYPES = {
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


# -----------------------------------------------------------------------------
# Generador Procedural de Geometría de Cubos (Mesh Voxel)
# -----------------------------------------------------------------------------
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
    idx = 0

    for face_id, normal, quad in faces:
        col = face_colors.get(face_id, (0.7, 0.7, 0.7, 1.0))
        for v in quad:
            vertex_writer.addData3(*v)
            normal_writer.addData3(*normal)
            color_writer.addData4(*col)

        # 2 triángulos por cara cuadrilátera
        triangles.addVertices(idx, idx + 1, idx + 2)
        triangles.addVertices(idx, idx + 2, idx + 3)
        idx += 4

    geom = Geom(vdata)
    geom.addPrimitive(triangles)
    node = GeomNode("cube_geom_node")
    node.addGeom(geom)
    return node


# -----------------------------------------------------------------------------
# Clase Principal de la Aplicación
# -----------------------------------------------------------------------------
class MinecraftApp(ShowBase):
    def __init__(self):
        super().__init__()

        # Configuración de ventana
        props = WindowProperties()
        props.setTitle("Minecraft Prototype - Python & Panda3D")
        props.setSize(1280, 720)
        self.win.requestProperties(props)
        self.disableMouse()  # Desactiva la cámara orbital por defecto de Panda3D

        # Color de fondo (Cielo diurno brillante)
        self.setBackgroundColor(0.53, 0.81, 0.98)

        # Configuración de Iluminación y Ambiente
        self.setup_lighting()

        # Estructuras de datos para el mundo voxel
        self.world = {}  # {(x, y, z): NodePath}
        self.block_templates = {}
        self.init_block_templates()

        # Selección de bloque actual
        self.current_block_type = 1

        # Estado del jugador
        self.player_pos = Point3(0.0, -12.0, 7.0)
        self.player_vel_z = 0.0
        self.is_grounded = False
        self.fly_mode = False

        # Orientación de cámara (Heading y Pitch)
        self.cam_h = 0.0
        self.cam_p = -10.0
        self.mouse_sensitivity = 0.18
        self.mouse_locked = True

        # Diccionario de teclas activas
        self.key_map = {
            "forward": False,
            "backward": False,
            "left": False,
            "right": False,
            "jump": False,
            "down": False,
        }

        # Nodo de referencia para transformar movimientos relativos al heading del jugador
        self.player_yaw_node = self.render.attachNewNode("player_yaw_node")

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

    # -------------------------------------------------------------------------
    # Iluminación y Atmósfera
    # -------------------------------------------------------------------------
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

    # -------------------------------------------------------------------------
    # Plantillas de Bloques Procedurales
    # -------------------------------------------------------------------------
    def init_block_templates(self):
        for block_id, data in BLOCK_TYPES.items():
            geom_node = build_cube_node(data["colors"])
            np = NodePath(geom_node)
            self.block_templates[block_id] = np

    # -------------------------------------------------------------------------
    # Raycasting (Selector de Bloques por Cámara)
    # -------------------------------------------------------------------------
    def setup_picker_ray(self):
        self.picker_traverser = CollisionTraverser("picker_traverser")
        self.picker_queue = CollisionHandlerQueue()

        # El rayo nace en la cámara y apunta hacia adelante (+Y en cámara local)
        self.picker_ray = CollisionRay(0, 0, 0, 0, 1, 0)
        self.picker_node = CollisionNode("picker_ray_node")
        self.picker_node.addSolid(self.picker_ray)
        self.picker_node.setFromCollideMask(COLLIDE_MASK_BLOCK)
        self.picker_node.setIntoCollideMask(BitMask32.allOff())

        self.picker_np = self.camera.attachNewNode(self.picker_node)
        self.picker_traverser.addCollider(self.picker_np, self.picker_queue)

    def create_selection_box(self):
        """Crea un contorno de alambre negro ligeramente mayor que un bloque para resaltar."""
        lines = LineSegs("block_selection_outline")
        lines.setColor(0.1, 0.1, 0.1, 0.9)
        lines.setThickness(2.2)
        s = 0.505  # Evita z-fighting con las caras del cubo

        # Base inferior
        lines.moveTo(-s, -s, -s)
        lines.drawTo(s, -s, -s)
        lines.drawTo(s, s, -s)
        lines.drawTo(-s, s, -s)
        lines.drawTo(-s, -s, -s)

        # Base superior
        lines.moveTo(-s, -s, s)
        lines.drawTo(s, -s, s)
        lines.drawTo(s, s, s)
        lines.drawTo(-s, s, s)
        lines.drawTo(-s, -s, s)

        # 4 aristas verticales
        lines.moveTo(-s, -s, -s)
        lines.drawTo(-s, -s, s)
        lines.moveTo(s, -s, -s)
        lines.drawTo(s, -s, s)
        lines.moveTo(s, s, -s)
        lines.drawTo(s, s, s)
        lines.moveTo(-s, s, -s)
        lines.drawTo(-s, s, s)

        outline_node = lines.create()
        np = self.render.attachNewNode(outline_node)
        np.hide()
        return np

    # -------------------------------------------------------------------------
    # Manejo de Bloques (Añadir / Eliminar)
    # -------------------------------------------------------------------------
    def add_block(self, coord, block_type_id):
        coord = (int(coord[0]), int(coord[1]), int(coord[2]))
        if coord in self.world:
            return

        template = self.block_templates.get(block_type_id)
        if not template:
            return

        # Instanciar el modelo del bloque
        block_np = self.render.attachNewNode(f"block_{coord[0]}_{coord[1]}_{coord[2]}")
        template.copyTo(block_np)
        block_np.setPos(*coord)

        # Sólido de colisión para el raycasting
        col_node = CollisionNode("block_collision")
        col_box = CollisionBox(Point3(0, 0, 0), 0.5, 0.5, 0.5)
        col_node.addSolid(col_box)
        col_node.setIntoCollideMask(COLLIDE_MASK_BLOCK)
        col_np = block_np.attachNewNode(col_node)
        col_np.setPythonTag("coord", coord)

        self.world[coord] = (block_np, block_type_id)

    def remove_block(self, coord):
        coord = (int(coord[0]), int(coord[1]), int(coord[2]))
        if coord in self.world:
            block_np, _ = self.world.pop(coord)
            block_np.removeNode()

    def is_solid_at(self, x, y, z):
        return (int(round(x)), int(round(y)), int(round(z))) in self.world

    # -------------------------------------------------------------------------
    # Generación Procedural de Mundo
    # -------------------------------------------------------------------------
    def generate_world(self):
        # Limpiar mundo existente
        for coord in list(self.world.keys()):
            self.remove_block(coord)

        grid_radius = 8  # Radio del terreno (-8 a +8, 17x17 columnas)
        tree_locations = [(-3, -3), (4, 3), (2, -4), (-4, 4)]

        for x in range(-grid_radius, grid_radius + 1):
            for y in range(-grid_radius, grid_radius + 1):
                # Altura suave mediante funciones trigonométricas
                h = int(round(3.0 + 1.8 * math.sin(x * 0.35) + 1.4 * math.cos(y * 0.40)))

                # Capa superficial de hierba
                self.add_block((x, y, h), 1)

                # Capa subsuperficial de tierra
                for dz in (1, 2):
                    self.add_block((x, y, h - dz), 2)

                # Base rocosa subterránea
                for z in range(0, h - 2):
                    self.add_block((x, y, z), 3)

                # Generar árboles en ubicaciones clave
                if (x, y) in tree_locations:
                    self.build_tree(x, y, h)

        self.update_hud()

    def build_tree(self, x, y, base_h):
        # Tronco de madera (3 bloques de alto)
        for tz in range(1, 4):
            self.add_block((x, y, base_h + tz), 4)

        # Copa de hojas (3x3 en la base y cruz en la cúspide)
        for lx in (-1, 0, 1):
            for ly in (-1, 0, 1):
                for lz in (4, 5):
                    if lx == 0 and ly == 0 and lz == 4:
                        continue  # Lugar del tronco
                    self.add_block((x + lx, y + ly, base_h + lz), 5)

        # Bloque superior de la copa
        self.add_block((x, y, base_h + 6), 5)

    # -------------------------------------------------------------------------
    # Controles de Entrada (Teclas y Ratón)
    # -------------------------------------------------------------------------
    def set_key(self, key, value):
        self.key_map[key] = value

    def setup_controls(self):
        # Movimiento WASD
        self.accept("w", self.set_key, ["forward", True])
        self.accept("w-up", self.set_key, ["forward", False])
        self.accept("s", self.set_key, ["backward", True])
        self.accept("s-up", self.set_key, ["backward", False])
        self.accept("a", self.set_key, ["left", True])
        self.accept("a-up", self.set_key, ["left", False])
        self.accept("d", self.set_key, ["right", True])
        self.accept("d-up", self.set_key, ["right", False])

        # Salto / Ascenso
        self.accept("space", self.set_key, ["jump", True])
        self.accept("space-up", self.set_key, ["jump", False])

        # Agacharse / Descenso en modo vuelo
        self.accept("shift", self.set_key, ["down", True])
        self.accept("shift-up", self.set_key, ["down", False])

        # Modos y funciones especiales
        self.accept("f", self.toggle_fly_mode)
        self.accept("r", self.generate_world)
        self.accept("escape", self.toggle_mouse_lock)

        # Selección de bloques (1 a 7)
        for i in range(1, 8):
            self.accept(str(i), self.select_block, [i])

        # Rueda del ratón para ciclar bloques
        self.accept("wheel_up", self.cycle_block, [-1])
        self.accept("wheel_down", self.cycle_block, [1])

        # Acciones de clic
        self.accept("mouse1", self.on_left_click)
        self.accept("mouse3", self.on_right_click)

    def select_block(self, block_id):
        if block_id in BLOCK_TYPES:
            self.current_block_type = block_id
            self.update_hud()

    def cycle_block(self, step):
        keys = list(BLOCK_TYPES.keys())
        idx = keys.index(self.current_block_type)
        new_idx = (idx + step) % len(keys)
        self.current_block_type = keys[new_idx]
        self.update_hud()

    def toggle_fly_mode(self):
        self.fly_mode = not self.fly_mode
        self.player_vel_z = 0.0
        self.update_hud()

    def toggle_mouse_lock(self):
        self.set_mouse_lock(not self.mouse_locked)

    def set_mouse_lock(self, locked):
        self.mouse_locked = locked
        props = WindowProperties()
        props.setCursorHidden(locked)
        self.win.requestProperties(props)
        if locked:
            cx = self.win.getXSize() // 2
            cy = self.win.getYSize() // 2
            self.win.movePointer(0, cx, cy)

    # -------------------------------------------------------------------------
    # Acciones con Bloques (Romper y Colocar)
    # -------------------------------------------------------------------------
    def on_left_click(self):
        if not self.mouse_locked:
            self.set_mouse_lock(True)
            return

        if self.targeted_block:
            self.remove_block(self.targeted_block)
            self.update_hud()

    def on_right_click(self):
        if not self.mouse_locked:
            self.set_mouse_lock(True)
            return

        if self.targeted_block and self.targeted_normal:
            target_pos = (
                self.targeted_block[0] + self.targeted_normal[0],
                self.targeted_block[1] + self.targeted_normal[1],
                self.targeted_block[2] + self.targeted_normal[2],
            )

            # Evitar colocar un bloque dentro del cuerpo del jugador
            px, py, pz = self.player_pos.x, self.player_pos.y, self.player_pos.z
            bx, by, bz = target_pos

            horizontal_overlap = (abs(px - bx) < 0.8) and (abs(py - by) < 0.8)
            vertical_overlap = (pz - 0.2 < bz + 0.5) and (pz + PLAYER_HEIGHT > bz - 0.5)

            if not (horizontal_overlap and vertical_overlap):
                self.add_block(target_pos, self.current_block_type)
                self.update_hud()

    # -------------------------------------------------------------------------
    # Interfaz en Pantalla (HUD)
    # -------------------------------------------------------------------------
    def setup_hud(self):
        # Punto de mira central
        self.crosshair = OnscreenText(
            text="+",
            pos=(0, 0),
            scale=0.08,
            fg=(1, 1, 1, 0.85),
            align=TextNode.ACenter,
            mayChange=False,
        )

        # Instrucciones de controles (Superior Izquierda)
        self.controls_hud = OnscreenText(
            text=(
                "WASD: Moverse | Espacio: Saltar/Subir | Shift: Bajar\n"
                "Clic Izq: Romper | Clic Der: Colocar | 1-7 o Rueda: Cambiar bloque\n"
                "F: Alternar Modo Vuelo | R: Regenerar mapa | ESC: Pausar raton"
            ),
            pos=(-1.3, 0.92),
            scale=0.042,
            fg=(1, 1, 1, 0.95),
            align=TextNode.ALeft,
            mayChange=False,
        )

        # Selector de Bloques Activo (Inferior Central)
        self.hotbar_hud = OnscreenText(
            text="",
            pos=(0.0, -0.88),
            scale=0.048,
            fg=(1, 1, 0.3, 1.0),
            align=TextNode.ACenter,
            mayChange=True,
        )

        # Estado del juego y telemetría (Inferior Izquierda)
        self.status_hud = OnscreenText(
            text="",
            pos=(-1.3, -0.92),
            scale=0.042,
            fg=(0.85, 0.85, 0.85, 0.9),
            align=TextNode.ALeft,
            mayChange=True,
        )

    def update_hud(self):
        # Construir texto de la barra de acceso rápido con bloque seleccionado
        items = []
        for k, v in BLOCK_TYPES.items():
            if k == self.current_block_type:
                items.append(f"[{k}: {v['name']}]")
            else:
                items.append(f"{k}: {v['name']}")
        self.hotbar_hud.setText("  ".join(items))

        # Texto de estado
        mode_str = "Vuelo (Creativo)" if self.fly_mode else "Supervivencia (Gravedad)"
        self.status_hud.setText(
            f"Modo: {mode_str} | Bloques: {len(self.world)} | "
            f"Pos: ({self.player_pos.x:.1f}, {self.player_pos.y:.1f}, {self.player_pos.z:.1f})"
        )

    # -------------------------------------------------------------------------
    # Game Loop: Tarea de Actualización Cuadro a Cuadro
    # -------------------------------------------------------------------------
    def update(self, task):
        dt = globalClock.getDt()
        if dt > 0.1:
            dt = 0.1  # Evita saltos físicos en caso de lag o tirones

        # 1. Procesar Orientación de Cámara con Ratón
        if self.mouse_locked and self.mouseWatcherNode.hasMouse():
            md = self.win.getPointer(0)
            cx = self.win.getXSize() // 2
            cy = self.win.getYSize() // 2
            dx = md.getX() - cx
            dy = md.getY() - cy

            self.cam_h -= dx * self.mouse_sensitivity
            self.cam_p -= dy * self.mouse_sensitivity
            self.cam_p = max(-89.0, min(89.0, self.cam_p))

            self.camera.setHpr(self.cam_h, self.cam_p, 0)
            self.win.movePointer(0, cx, cy)

        # Actualizar orientación horizontal del jugador
        self.player_yaw_node.setH(self.cam_h)

        # 2. Calcular Vector de Movimiento Local
        local_move = Vec3(0, 0, 0)
        if self.key_map["forward"]:
            local_move += Vec3(0, 1, 0)
        if self.key_map["backward"]:
            local_move += Vec3(0, -1, 0)
        if self.key_map["left"]:
            local_move += Vec3(-1, 0, 0)
        if self.key_map["right"]:
            local_move += Vec3(1, 0, 0)

        if local_move.lengthSquared() > 0.001:
            local_move.normalize()

        # Transformar vector de movimiento local al espacio global del mundo
        world_move = self.render.getRelativeVector(self.player_yaw_node, local_move)

        # 3. Física del Jugador (Modo Vuelo vs Modo Supervivencia)
        if self.fly_mode:
            # Modo Vuelo: Movimiento libre en los 3 ejes
            speed = FLY_SPEED
            vz = 0.0
            if self.key_map["jump"]:
                vz += speed
            if self.key_map["down"]:
                vz -= speed

            self.player_pos.x += world_move.x * speed * dt
            self.player_pos.y += world_move.y * speed * dt
            self.player_pos.z += vz * dt
        else:
            # Modo Supervivencia: Gravedad y colisiones con el suelo y paredes
            speed = MOVE_SPEED

            # Desplazamiento horizontal con detección simple de colisión
            new_x = self.player_pos.x + world_move.x * speed * dt
            new_y = self.player_pos.y + world_move.y * speed * dt

            # Colisión horizontal eje X
            foot_z = self.player_pos.z + 0.1
            torso_z = self.player_pos.z + 1.1
            if not (self.is_solid_at(new_x + (PLAYER_RADIUS if world_move.x > 0 else -PLAYER_RADIUS), self.player_pos.y, foot_z) or
                    self.is_solid_at(new_x + (PLAYER_RADIUS if world_move.x > 0 else -PLAYER_RADIUS), self.player_pos.y, torso_z)):
                self.player_pos.x = new_x

            # Colisión horizontal eje Y
            if not (self.is_solid_at(self.player_pos.x, new_y + (PLAYER_RADIUS if world_move.y > 0 else -PLAYER_RADIUS), foot_z) or
                    self.is_solid_at(self.player_pos.x, new_y + (PLAYER_RADIUS if world_move.y > 0 else -PLAYER_RADIUS), torso_z)):
                self.player_pos.y = new_y

            # Aplicar Gravedad
            self.player_vel_z -= GRAVITY * dt
            self.player_pos.z += self.player_vel_z * dt

            # Comprobar apoyo sobre suelo (bloque inferior)
            block_below_z = math.floor(self.player_pos.z)
            if self.is_solid_at(self.player_pos.x, self.player_pos.y, block_below_z):
                floor_level = block_below_z + 0.5 + 0.5  # Centro del bloque (0.5) + semialtura (0.5) = 1.0
                if self.player_pos.z <= floor_level:
                    self.player_pos.z = floor_level
                    self.player_vel_z = 0.0
                    self.is_grounded = True
            else:
                self.is_grounded = False

            # Salto
            if self.key_map["jump"] and self.is_grounded:
                self.player_vel_z = JUMP_FORCE
                self.is_grounded = False

            # Suelo de seguridad para no caer al infinito
            if self.player_pos.z < -10.0:
                self.player_pos = Point3(0, 0, 10)
                self.player_vel_z = 0.0

        # Posicionar la cámara en la altura de los ojos del jugador
        self.camera.setPos(
            self.player_pos.x,
            self.player_pos.y,
            self.player_pos.z + PLAYER_EYE_HEIGHT,
        )

        # 4. Raycasting para Bloque Apuntado (Selección interactiva)
        self.picker_traverser.traverse(self.render)

        self.targeted_block = None
        self.targeted_normal = None

        if self.picker_queue.getNumEntries() > 0:
            self.picker_queue.sortEntries()
            entry = self.picker_queue.getEntry(0)

            hit_point = entry.getSurfacePoint(self.render)
            dist = (hit_point - self.camera.getPos(self.render)).length()

            if dist <= REACH_DISTANCE:
                col_np = entry.getIntoNodePath()
                coord = col_np.getPythonTag("coord")
                if coord is not None:
                    normal = entry.getSurfaceNormal(self.render)
                    self.targeted_block = coord
                    self.targeted_normal = (
                        int(round(normal.x)),
                        int(round(normal.y)),
                        int(round(normal.z)),
                    )

                    # Posicionar y mostrar contorno de selección
                    self.selection_box.setPos(*coord)
                    self.selection_box.show()

        if not self.targeted_block:
            self.selection_box.hide()

        # Actualizar telemetría de HUD cada cuadro
        self.update_hud()
        return task.cont


# -----------------------------------------------------------------------------
# Punto de Entrada
# -----------------------------------------------------------------------------
if __name__ == "__main__":
    app = MinecraftApp()
    app.run()