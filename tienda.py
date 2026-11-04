import customtkinter as ctk
import mysql.connector
from mysql.connector import Error
import tkinter.messagebox as messagebox
from abc import ABC, abstractmethod

# Configuración de apariencia
ctk.set_appearance_mode("Light")

# Paleta de colores extraída de tus diseños
COLOR_BG_PANEL = "#f4f7f9"       # Fondo general extra claro
COLOR_SIDEBAR = "#aebde6"        # Azul grisáceo del menú
COLOR_SIDEBAR_ACTIVE = "#dce4f2" # Item seleccionado en menú
COLOR_CARD = "#ffffff"           # Tarjetas blancas
COLOR_PRIMARY = "#334155"        # Texto y botones oscuros
COLOR_TEXT_MUTED = "#64748b"     # Textos secundarios
COLOR_BORDER = "#e2e8f0"         # Bordes de tarjetas y tablas
COLOR_SUCCESS_BG = "#d1fae5"     # Fondo etiqueta "En stock"
COLOR_SUCCESS_TXT = "#065f46"    # Texto etiqueta "En stock"

# ==========================================
# 1. BASE DE DATOS Y SESIÓN
# ==========================================
class DatabaseHelper:
    def __init__(self):
        self.__host = "localhost"
        self.__user = "root"
        self.__password = "" 
        self.__database = "abarrotes"
        self.__connection = None

    def conectar(self):
        try:
            self.__connection = mysql.connector.connect(host=self.__host, user=self.__user, password=self.__password, database=self.__database)
            return self.__connection.is_connected()
        except Error as e:
            print(f"Error BD: {e}")
            return False

    def ejecutar_consulta(self, query, parametros=None, fetch=False):
        if not self.__connection or not self.__connection.is_connected():
            self.conectar()
        cursor = self.__connection.cursor(dictionary=True)
        try:
            cursor.execute(query, parametros or ())
            if fetch: return cursor.fetchall()
            self.__connection.commit()
            return cursor.lastrowid
        except Error:
            return None
        finally:
            cursor.close()

    def inicializar_catalogos(self):
        if not self.conectar(): return
        if not self.ejecutar_consulta("SELECT * FROM categoria LIMIT 1", fetch=True):
            self.ejecutar_consulta("INSERT INTO categoria (nombre) VALUES ('General')")
        if not self.ejecutar_consulta("SELECT * FROM proveedor LIMIT 1", fetch=True):
            self.ejecutar_consulta("INSERT INTO proveedor (nombreempresa, contacto, telefono) VALUES ('Proveedor Default', 'N/A', '0000')")
        if not self.ejecutar_consulta("SELECT * FROM metodo_pago LIMIT 1", fetch=True):
            self.ejecutar_consulta("INSERT INTO metodo_pago (nombre) VALUES ('Efectivo'), ('Tarjeta')")
        if not self.ejecutar_consulta("SELECT * FROM rol LIMIT 1", fetch=True):
            self.ejecutar_consulta("INSERT INTO rol (nombre) VALUES ('Administrador')")
        if not self.ejecutar_consulta("SELECT * FROM usuario LIMIT 1", fetch=True):
            self.ejecutar_consulta("INSERT INTO usuario (nombre, correo, passwordhash, idrol) VALUES ('Administrador', 'admin', '123', 1)")

class SesionUsuario:
    _instancia = None
    def __new__(cls):
        if cls._instancia is None:
            cls._instancia = super(SesionUsuario, cls).__new__(cls)
            cls._instancia.__usuario_actual = None
        return cls._instancia
    def iniciar_sesion(self, id_usuario, nombre, rol): self.__usuario_actual = {"id": id_usuario, "nombre": nombre, "rol": rol}
    def get_usuario_actual(self): return self.__usuario_actual

class VistaBase(ctk.CTkFrame, ABC):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color=COLOR_BG_PANEL)
        self.controller = controller
        self.db = DatabaseHelper()
        self.sesion = SesionUsuario()
        self.construir_interfaz()
    @abstractmethod
    def construir_interfaz(self): pass
    @abstractmethod
    def actualizar_datos(self): pass

# ==========================================
# 2. VISTAS DEL SISTEMA (IDÉNTICAS AL DISEÑO)
# ==========================================
class ProductosView(VistaBase):
    def construir_interfaz(self):
        main_box = ctk.CTkFrame(self, fg_color="transparent")
        main_box.pack(fill="both", expand=True, padx=40, pady=30)
        
        # Encabezado
        header_frame = ctk.CTkFrame(main_box, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 15))
        ctk.CTkLabel(header_frame, text="Productos", font=("Helvetica", 24, "bold"), text_color=COLOR_PRIMARY).pack(anchor="w")
        ctk.CTkLabel(header_frame, text="Gestiona el inventario, revisa disponibilidad y accede a acciones rápidas.", font=("Helvetica", 13, "bold"), text_color=COLOR_PRIMARY).pack(anchor="w")
        
        # Buscador y Botón Agregar[cite: 4]
        action_bar = ctk.CTkFrame(main_box, fg_color="transparent")
        action_bar.pack(fill="x", pady=(0, 20))
        search_box = ctk.CTkFrame(action_bar, fg_color=COLOR_CARD, border_width=1, border_color=COLOR_BORDER, corner_radius=8, height=38)
        search_box.pack(side="left", expand=True, fill="x", padx=(0, 15))
        search_box.pack_propagate(False)
        ctk.CTkEntry(search_box, placeholder_text="Buscar algún producto", fg_color="transparent", border_width=0, text_color=COLOR_PRIMARY).pack(side="left", fill="x", expand=True, padx=10)
        ctk.CTkLabel(search_box, text="🔍", text_color=COLOR_TEXT_MUTED).pack(side="right", padx=10)
        
        ctk.CTkButton(action_bar, text="Agregar producto +", fg_color=COLOR_PRIMARY, text_color="white", corner_radius=6, height=38, font=("Helvetica", 12), command=self.modal_agregar_producto).pack(side="right")
        
        # Tarjetas de Métricas[cite: 4]
        self.metrics_frame = ctk.CTkFrame(main_box, fg_color="transparent")
        self.metrics_frame.pack(fill="x", pady=(0, 20))
        
        # Contenedor de la Tabla con borde
        table_container = ctk.CTkFrame(main_box, fg_color=COLOR_CARD, border_width=1, border_color=COLOR_BORDER, corner_radius=10)
        table_container.pack(fill="both", expand=True)
        
        self.table_frame = ctk.CTkScrollableFrame(table_container, fg_color="transparent")
        self.table_frame.pack(fill="both", expand=True, padx=5, pady=5)

    def actualizar_datos(self):
        # Actualizar Métricas[cite: 4]
        for w in self.metrics_frame.winfo_children(): w.destroy()
        
        stats = self.db.ejecutar_consulta("SELECT COUNT(*) as t, SUM(CASE WHEN stockactual > 0 THEN 1 ELSE 0 END) as s FROM producto", fetch=True)[0]
        datos_metricas = [("Total de productos", str(stats['t'])), ("En stock", str(stats['s'])), ("Última actualización", "Hoy")]
        
        for label, val in datos_metricas:
            card = ctk.CTkFrame(self.metrics_frame, fg_color=COLOR_CARD, border_width=1, border_color=COLOR_BORDER, corner_radius=8, height=75)
            card.pack(side="left", padx=(0, 10), expand=True, fill="both")
            card.pack_propagate(False)
            ctk.CTkLabel(card, text=label, font=("Helvetica", 12), text_color=COLOR_TEXT_MUTED).pack(anchor="w", padx=15, pady=(10, 0))
            ctk.CTkLabel(card, text=val, font=("Helvetica", 18, "bold"), text_color=COLOR_PRIMARY).pack(anchor="w", padx=15)

        # Actualizar Tabla[cite: 4]
        for w in self.table_frame.winfo_children(): w.destroy()
        
        headers = ["Producto", "Código", "Precio", "Inventario", "Estado", "Acciones"]
        for idx, h in enumerate(headers):
            ctk.CTkLabel(self.table_frame, text=h, font=("Helvetica", 12, "bold"), text_color=COLOR_PRIMARY).grid(row=0, column=idx, padx=20, pady=15, sticky="w")
            
        productos = self.db.ejecutar_consulta("SELECT * FROM producto", fetch=True)
        if productos:
            for i, p in enumerate(productos, start=1):
                # Columna 1: Nombre en dos líneas[cite: 4]
                col1 = ctk.CTkFrame(self.table_frame, fg_color="transparent")
                col1.grid(row=i, column=0, padx=20, pady=10, sticky="w")
                ctk.CTkLabel(col1, text=p['nombre'], font=("Helvetica", 13, "bold"), text_color=COLOR_PRIMARY).pack(anchor="w")
                ctk.CTkLabel(col1, text=f"Categoría {p['idcategoria']}", font=("Helvetica", 11), text_color=COLOR_TEXT_MUTED).pack(anchor="w")
                
                ctk.CTkLabel(self.table_frame, text=p['codigobarras'], font=("Helvetica", 12), text_color=COLOR_TEXT_MUTED).grid(row=i, column=1, padx=20, sticky="w")
                ctk.CTkLabel(self.table_frame, text=f"${p['precioventa']}", font=("Helvetica", 13, "bold"), text_color=COLOR_PRIMARY).grid(row=i, column=2, padx=20, sticky="w")
                ctk.CTkLabel(self.table_frame, text=f"{p['stockactual']} pz", font=("Helvetica", 13, "bold"), text_color=COLOR_PRIMARY).grid(row=i, column=3, padx=20, sticky="w")
                
                # Etiqueta Estado (Píldora)[cite: 4]
                estado_frame = ctk.CTkFrame(self.table_frame, fg_color=COLOR_SUCCESS_BG if p['stockactual'] > 0 else "#fee2e2", corner_radius=12)
                estado_frame.grid(row=i, column=4, padx=20, sticky="w")
                texto_estado = "En stock" if p['stockactual'] > 0 else "Agotado"
                color_texto = COLOR_SUCCESS_TXT if p['stockactual'] > 0 else "#991b1b"
                ctk.CTkLabel(estado_frame, text=texto_estado, font=("Helvetica", 11, "bold"), text_color=color_texto).pack(padx=10, pady=2)
                
                # Botones Acción[cite: 4]
                acciones = ctk.CTkFrame(self.table_frame, fg_color="transparent")
                acciones.grid(row=i, column=5, padx=20, sticky="w")
                ctk.CTkButton(acciones, text="📝", width=32, height=32, fg_color="transparent", border_width=1, border_color=COLOR_BORDER, text_color=COLOR_PRIMARY, hover_color="#f1f5f9").pack(side="left", padx=3)
                ctk.CTkButton(acciones, text="🗑️", width=32, height=32, fg_color="transparent", border_width=1, border_color=COLOR_BORDER, text_color=COLOR_PRIMARY, hover_color="#f1f5f9").pack(side="left", padx=3)

    def modal_agregar_producto(self):
        modal = ctk.CTkToplevel(self)
        modal.title("Nuevo Producto")
        modal.geometry("400x550")
        modal.grab_set() 
        inner = ctk.CTkFrame(modal, fg_color="transparent")
        inner.pack(padx=30, pady=20, fill="both", expand=True)
        entradas = {}
        for key, titulo in [("codigobarras", "Código"), ("nombre", "Nombre"), ("preciocompra", "Costo $"), ("precioventa", "Precio Venta $"), ("stockactual", "Stock")]:
            ctk.CTkLabel(inner, text=titulo, font=("Helvetica", 12, "bold")).pack(anchor="w", pady=(10,0))
            ent = ctk.CTkEntry(inner, height=35)
            ent.pack(fill="x", pady=(0, 5))
            entradas[key] = ent
            
        def guardar():
            try:
                self.db.ejecutar_consulta("INSERT INTO producto (codigobarras, nombre, idcategoria, idproveedor, preciocompra, precioventa, stockactual, stockminimo) VALUES (%s, %s, 1, 1, %s, %s, %s, 0)", 
                    (entradas['codigobarras'].get(), entradas['nombre'].get(), float(entradas['preciocompra'].get()), float(entradas['precioventa'].get()), int(entradas['stockactual'].get())))
                modal.destroy()
                self.actualizar_datos()
            except: messagebox.showerror("Error", "Datos inválidos.")
        ctk.CTkButton(inner, text="Guardar", fg_color=COLOR_PRIMARY, height=40, command=guardar).pack(pady=25, fill="x")


class ProveedoresView(VistaBase):
    def construir_interfaz(self):
        main_box = ctk.CTkFrame(self, fg_color="transparent")
        main_box.pack(fill="both", expand=True, padx=40, pady=30)
        
        # Encabezado[cite: 5]
        header_frame = ctk.CTkFrame(main_box, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 15))
        titles = ctk.CTkFrame(header_frame, fg_color="transparent")
        titles.pack(side="left")
        ctk.CTkLabel(titles, text="Proveedores", font=("Helvetica", 24, "bold"), text_color=COLOR_PRIMARY).pack(anchor="w")
        ctk.CTkLabel(titles, text="Gestiona contactos, teléfonos y acciones de cada proveedor desde un solo lugar.", font=("Helvetica", 13, "bold"), text_color=COLOR_PRIMARY).pack(anchor="w")
        
        actions = ctk.CTkFrame(header_frame, fg_color="transparent")
        actions.pack(side="right", fill="y")
        self.lbl_conteo = ctk.CTkLabel(actions, text="0 proveedores", font=("Helvetica", 12, "bold"), text_color=COLOR_PRIMARY, fg_color="transparent", border_width=1, border_color=COLOR_BORDER, corner_radius=6)
        self.lbl_conteo.pack(side="left", padx=10, ipadx=10, ipady=5)
        ctk.CTkButton(actions, text="Agregar proveedor", fg_color=COLOR_PRIMARY, corner_radius=6, height=35, command=self.modal_agregar).pack(side="left")
        
        # Buscador[cite: 5]
        search_bar = ctk.CTkFrame(main_box, fg_color="transparent")
        search_bar.pack(fill="x", pady=(0, 20))
        s_box = ctk.CTkFrame(search_bar, fg_color=COLOR_CARD, border_width=1, border_color=COLOR_BORDER, corner_radius=8, height=38)
        s_box.pack(side="left", expand=True, fill="x", padx=(0, 15))
        s_box.pack_propagate(False)
        ctk.CTkEntry(s_box, placeholder_text="Buscar algún proveedor", fg_color="transparent", border_width=0).pack(side="left", fill="x", expand=True, padx=10)
        ctk.CTkButton(search_bar, text="Todos los proveedores", fg_color="#e2e8f0", text_color=COLOR_PRIMARY, hover_color="#cbd5e1", corner_radius=6, height=38).pack(side="right")
        
        # Tarjetas de Métricas[cite: 5]
        self.metrics_frame = ctk.CTkFrame(main_box, fg_color="transparent")
        self.metrics_frame.pack(fill="x", pady=(0, 20))
        
        # Tabla[cite: 5]
        table_container = ctk.CTkFrame(main_box, fg_color=COLOR_CARD, border_width=1, border_color=COLOR_BORDER, corner_radius=10)
        table_container.pack(fill="both", expand=True)
        self.table_frame = ctk.CTkScrollableFrame(table_container, fg_color="transparent")
        self.table_frame.pack(fill="both", expand=True, padx=5, pady=5)

    def actualizar_datos(self):
        for w in self.metrics_frame.winfo_children(): w.destroy()
        
        provs = self.db.ejecutar_consulta("SELECT * FROM proveedor", fetch=True)
        total_p = len(provs) if provs else 0
        self.lbl_conteo.configure(text=f"{total_p} proveedor registrado" if total_p == 1 else f"{total_p} proveedores")
        
        # Métricas[cite: 5]
        datos = [("Total", str(total_p), "proveedor registrado"), ("Contactos", str(total_p), "persona de contacto"), ("Teléfonos", str(total_p), "número registrado")]
        for top, mid, bot in datos:
            card = ctk.CTkFrame(self.metrics_frame, fg_color=COLOR_CARD, border_width=1, border_color=COLOR_BORDER, corner_radius=8, height=85)
            card.pack(side="left", padx=(0, 10), expand=True, fill="both")
            card.pack_propagate(False)
            ctk.CTkLabel(card, text=top, font=("Helvetica", 12), text_color=COLOR_TEXT_MUTED).pack(anchor="w", padx=15, pady=(10, 0))
            ctk.CTkLabel(card, text=mid, font=("Helvetica", 18, "bold"), text_color=COLOR_PRIMARY).pack(anchor="w", padx=15)
            ctk.CTkLabel(card, text=bot, font=("Helvetica", 11), text_color=COLOR_TEXT_MUTED).pack(anchor="w", padx=15)

        # Llenar Tabla[cite: 5]
        for w in self.table_frame.winfo_children(): w.destroy()
        headers = ["Proveedor", "Contacto", "Teléfono", "Acciones"]
        for idx, h in enumerate(headers):
            ctk.CTkLabel(self.table_frame, text=h, font=("Helvetica", 12, "bold"), text_color=COLOR_PRIMARY).grid(row=0, column=idx, padx=20, pady=15, sticky="w")
            
        if provs:
            for i, p in enumerate(provs, start=1):
                col1 = ctk.CTkFrame(self.table_frame, fg_color="transparent")
                col1.grid(row=i, column=0, padx=20, pady=10, sticky="w")
                ctk.CTkLabel(col1, text=p['nombreempresa'], font=("Helvetica", 13, "bold"), text_color=COLOR_PRIMARY).pack(anchor="w")
                ctk.CTkLabel(col1, text="Proveedor registrado", font=("Helvetica", 11), text_color=COLOR_TEXT_MUTED).pack(anchor="w")
                
                ctk.CTkLabel(self.table_frame, text=p['contacto'], font=("Helvetica", 12), text_color=COLOR_TEXT_MUTED).grid(row=i, column=1, padx=20, sticky="w")
                ctk.CTkLabel(self.table_frame, text=p['telefono'], font=("Helvetica", 12), text_color=COLOR_TEXT_MUTED).grid(row=i, column=2, padx=20, sticky="w")
                
                # Botones con texto e ícono[cite: 5]
                acciones = ctk.CTkFrame(self.table_frame, fg_color="transparent")
                acciones.grid(row=i, column=3, padx=20, sticky="w")
                ctk.CTkButton(acciones, text="📝 Editar", width=70, height=30, fg_color="transparent", border_width=1, border_color=COLOR_BORDER, text_color=COLOR_PRIMARY, font=("Helvetica", 11, "bold")).pack(side="left", padx=3)
                ctk.CTkButton(acciones, text="🗑️ Eliminar", width=70, height=30, fg_color="transparent", border_width=1, border_color=COLOR_BORDER, text_color=COLOR_PRIMARY, font=("Helvetica", 11, "bold")).pack(side="left", padx=3)
        else:
            ctk.CTkLabel(self.table_frame, text="No hay más proveedores registrados.", text_color=COLOR_TEXT_MUTED, font=("Helvetica", 12)).grid(row=1, column=0, columnspan=4, pady=20)

    def modal_agregar(self):
        modal = ctk.CTkToplevel(self)
        modal.title("Nuevo Proveedor")
        modal.geometry("350x350")
        modal.grab_set()
        inner = ctk.CTkFrame(modal, fg_color="transparent")
        inner.pack(padx=30, pady=20, fill="both", expand=True)
        entradas = {}
        for key, titulo in [("empresa", "Empresa"), ("contacto", "Contacto"), ("telefono", "Teléfono")]:
            ctk.CTkLabel(inner, text=titulo, font=("Helvetica", 12, "bold")).pack(anchor="w", pady=(10,0))
            ent = ctk.CTkEntry(inner, height=35)
            ent.pack(fill="x", pady=(0, 5))
            entradas[key] = ent
        def guardar():
            self.db.ejecutar_consulta("INSERT INTO proveedor (nombreempresa, contacto, telefono) VALUES (%s, %s, %s)", (entradas['empresa'].get(), entradas['contacto'].get(), entradas['telefono'].get()))
            modal.destroy()
            self.actualizar_datos()
        ctk.CTkButton(inner, text="Guardar", fg_color=COLOR_PRIMARY, height=40, command=guardar).pack(pady=25, fill="x")


# ==========================================
# 3. CONTROLADOR PRINCIPAL Y MENÚ LATERAL
# ==========================================
class MainDashboardView(VistaBase):
    def construir_interfaz(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # Menú Lateral
        self.sidebar = ctk.CTkFrame(self, fg_color=COLOR_SIDEBAR, width=250, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)
        
        self.content_area = ctk.CTkFrame(self, fg_color=COLOR_BG_PANEL, corner_radius=0)
        self.content_area.grid(row=0, column=1, sticky="nsew")
        self.content_area.grid_rowconfigure(0, weight=1)
        self.content_area.grid_columnconfigure(0, weight=1)
        
        self.vistas = {
            "Productos": ProductosView(self.content_area, self.controller),
            "Proveedores": ProveedoresView(self.content_area, self.controller)
        }
        for view in self.vistas.values(): view.grid(row=0, column=0, sticky="nsew")
        self.setup_sidebar()

    def setup_sidebar(self):
        # Título superior del menú[cite: 4]
        title_box = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        title_box.pack(fill="x", pady=(30, 20), padx=20)
        ctk.CTkLabel(title_box, text="⌂", font=("Helvetica", 24)).pack(side="left", padx=(0,10))
        ctk.CTkLabel(title_box, text="Inventario de abarrotes", font=("Helvetica", 14, "bold"), text_color=COLOR_PRIMARY).pack(side="left")
        
        # Línea divisoria oscura[cite: 4]
        ctk.CTkFrame(self.sidebar, fg_color="#475569", height=2).pack(fill="x", pady=(0, 20))
        
        self.nav_buttons = {}
        # Íconos y menú
        opciones = [("🛒", "Punto de venta"), ("📦", "Productos"), ("💳", "Proveedores"), ("👥", "Empleados")]
        
        for icon, titulo in opciones:
            btn = ctk.CTkButton(self.sidebar, text=f"  {icon}   {titulo}", fg_color="transparent", text_color=COLOR_PRIMARY,
                                hover_color=COLOR_SIDEBAR_ACTIVE, anchor="w", height=50, font=("Helvetica", 15, "bold"), corner_radius=0)
            if titulo in self.vistas:
                btn.configure(command=lambda t=titulo: self.cambiar_vista(t))
            btn.pack(fill="x", pady=2)
            self.nav_buttons[titulo] = btn

        # Footer[cite: 4]
        self.footer = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.footer.pack(side="bottom", fill="x", padx=20, pady=30)
        ctk.CTkFrame(self.footer, fg_color="#cbd5e1", height=1).pack(fill="x", pady=(0,10))
        ctk.CTkLabel(self.footer, text="Sesión activa", font=("Helvetica", 11), text_color=COLOR_TEXT_MUTED).pack(anchor="w")
        ctk.CTkLabel(self.footer, text="Administrador", font=("Helvetica", 13, "bold"), text_color=COLOR_PRIMARY).pack(anchor="w")

    def actualizar_datos(self):
        self.cambiar_vista("Productos")

    def cambiar_vista(self, nombre_vista):
        for k, btn in self.nav_buttons.items():
            btn.configure(fg_color=COLOR_SIDEBAR_ACTIVE if k == nombre_vista else "transparent")
        vista = self.vistas[nombre_vista]
        vista.actualizar_datos()
        vista.tkraise()

# ==========================================
# 4. INICIO DE LA APP
# ==========================================
class SistemaAbarrotesApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Sistema de Punto de Venta")
        self.geometry("1200x750")
        self.configure(fg_color=COLOR_BG_PANEL)
        
        self.db = DatabaseHelper()
        self.db.inicializar_catalogos() # Crea la base si está vacía
        
        self.dashboard_view = MainDashboardView(self, self)
        self.dashboard_view.pack(fill="both", expand=True)
        self.dashboard_view.actualizar_datos()

if __name__ == "__main__":
    app = SistemaAbarrotesApp()
    app.mainloop()