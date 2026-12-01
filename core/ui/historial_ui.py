"""Guardado automático y ventana «Historial» de las calculadoras."""

import functools
import logging
import re
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import messagebox

from core import historial
from core.ui import preferencias
from core.ui.ctk_compat import ctk
from core.ui.historial_modulos import (
    ADAPTADORES,
    adaptador_de,
    resultado_corto,
)
from core.ui.tema import (
    ACENTO,
    FONDO_CALCULADORA,
    FONDO_PANEL,
    TEXTO_CLARO,
    estilo_boton_principal,
    estilo_boton_secundario,
    estilo_menu_desplegable,
    estilo_panel_contenedor,
)

_registro = logging.getLogger("heyalgb.historial")
_GRIS = "#b8b8b8"
ESTE_MODULO = "Este módulo"
TODOS = "Todos los módulos"
# «Error absoluto: …» es un resultado de Análisis de Errores, no un fallo.
_ES_ERROR = re.compile(r"error\b(?! (absoluto|relativo|porcentual))", re.IGNORECASE)


# ------------------------------------------------------- guardado automático

def guarda_en_historial(metodo):
    """Decora el método que calcula: si no hubo error, guarda el ejercicio."""

    @functools.wraps(metodo)
    def envoltura(self, *argumentos, **opciones):
        ventana = self.winfo_toplevel() if historial.guardado_habilitado() else None
        en_recorrido = getattr(ventana, "_recorrido", None) is not None
        devuelto = metodo(self, *argumentos, **opciones)
        if ventana is not None and not en_recorrido:
            registrar(ventana, metodo.__name__)
        return devuelto

    return envoltura


def registrar(ventana, accion):
    """Guarda el ejercicio en pantalla. Nunca interrumpe la calculadora."""
    try:
        if not historial.guardado_habilitado():
            return False
        adaptador = adaptador_de(ventana)
        if adaptador is None:
            return False
        operacion = adaptador.operacion(ventana, accion)
        if operacion is None:
            return False
        consola = adaptador.consola(ventana, operacion)
        texto = consola.get("1.0", "end-1c").strip()
        if not texto or _ES_ERROR.match(texto):
            return False
        datos = adaptador.leer(ventana, operacion)
        resultado = resultado_corto(adaptador, datos, texto)
        if resultado is None:
            return False
        return historial.guardar(
            adaptador.modulo, adaptador.tipo(datos), datos, resultado
        )
    except Exception:
        _registro.exception("No se pudo guardar el ejercicio en el historial.")
        return False


# ------------------------------------------------------------ cargar ejercicio

def recordar_inicial(ventana, panel=None):
    """Recuerda los valores con los que abre la ventana (no son del usuario)."""
    adaptador = adaptador_de(ventana)
    if adaptador is None:
        return
    iniciales = ventana.__dict__.setdefault("_historial_iniciales", [])
    try:
        for operacion in adaptador.operaciones_iniciales(ventana, panel):
            iniciales.append(adaptador.leer(ventana, operacion))
    except Exception:
        _registro.debug("Sin valores iniciales que recordar.", exc_info=True)


def _textos(valor):
    if isinstance(valor, dict):
        for clave, contenido in valor.items():
            if clave not in ("operacion", "formato", "metodo", "opcion"):
                yield from _textos(contenido)
    elif isinstance(valor, (list, tuple)):
        for contenido in valor:
            yield from _textos(contenido)
    elif isinstance(valor, str) and valor:
        yield valor


def _se_perderian_datos(ventana, adaptador, datos):
    """True si en pantalla hay datos propios que no están en el historial."""
    operacion = datos["operacion"]
    if not isinstance(adaptador, _CON_OPERACIONES_SEPARADAS):
        operacion = adaptador.operacion(ventana, "")
        if operacion is None:
            return False
    actuales = adaptador.leer(ventana, operacion)
    escritos = list(_textos(actuales))
    return (
        bool(escritos)
        and escritos != list(_textos(datos))
        and not any(
            escritos == list(_textos(inicial))
            for inicial in getattr(ventana, "_historial_iniciales", [])
        )
        and not historial.existe(adaptador.modulo, actuales)
    )


# En estos módulos cada operación tiene sus propias casillas: cargar un
# ejercicio solo reemplaza las de su operación.
_CON_OPERACIONES_SEPARADAS = (
    type(ADAPTADORES["VistaMetodosNumericos"]),
    type(ADAPTADORES["VistaSistemasNumericos"]),
)


def cargar_ejercicio(ventana, ejercicio, confirmar=True):
    """Llena las casillas con el ejercicio guardado, sin calcular."""
    adaptador, datos = adaptador_de(ventana), ejercicio["datos"]
    try:
        if (
            confirmar
            and _se_perderian_datos(ventana, adaptador, datos)
            and not messagebox.askyesno(
                "Cargar del historial",
                "Hay datos escritos que no están en el historial. "
                "¿Desea reemplazarlos por el ejercicio guardado?",
                parent=ventana,
            )
        ):
            return False
        adaptador.aplicar(ventana, datos)
        adaptador.mostrar(
            ventana,
            datos,
            f"Ejercicio cargado del historial: {ejercicio['tipo']}.\n"
            f"Revise los datos y pulse «{adaptador.nombre_boton(datos)}».",
        )
    except Exception:
        _registro.exception("No se pudo cargar el ejercicio %s.", ejercicio.get("id"))
        messagebox.showerror(
            "Cargar del historial",
            "No se pudo cargar este ejercicio. Puede borrarlo del historial.",
            parent=ventana,
        )
        return False
    guardia = getattr(ventana, "_guardia_cambios", None)
    if guardia is not None:
        # Ya está guardado: volver al menú no pierde nada.
        guardia.modificada = False
    return True


def _dashboard_de(ventana):
    return getattr(ventana.nametowidget("."), "_dashboard", None)


def abrir_en_su_modulo(ventana, ejercicio):
    """Vuelve al menú, abre el módulo del ejercicio y lo carga."""
    dashboard = _dashboard_de(ventana)
    nombre_vista, adaptador = next(
        (nombre, adaptador)
        for nombre, adaptador in ADAPTADORES.items()
        if adaptador.modulo == ejercicio["modulo"]
    )
    actual = ventana
    while actual is not dashboard.root:
        padre = actual.master
        if not actual.volver():
            return False
        actual = padre
    getattr(dashboard, adaptador.abrir)()
    destino = dashboard.ventana_activa
    if adaptador.abrir_secundaria is not None:
        getattr(destino, adaptador.abrir_secundaria)()
        destino = next(
            (
                hija
                for hija in destino.winfo_children()
                if type(hija).__name__ == nombre_vista
            ),
            None,
        )
    if destino is None:
        return False
    return cargar_ejercicio(destino, ejercicio, confirmar=False)


# ------------------------------------------------------------ ventana

def abrir_historial(ventana):
    """Abre (o trae al frente) el historial de ``ventana``."""
    if getattr(ventana, "_recorrido", None) is not None:
        messagebox.showinfo(
            "Historial",
            "El historial estará disponible al terminar el recorrido guiado.",
            parent=ventana,
        )
        return None
    existente = getattr(ventana, "_ventana_historial", None)
    if existente is not None and existente.winfo_exists():
        existente.lift()
        existente.focus_force()
        return existente
    ventana._ventana_historial = VentanaHistorial(ventana)
    return ventana._ventana_historial


def _dia(fecha):
    hoy = datetime.now().date()
    if fecha.date() == hoy:
        return "Hoy"
    if fecha.date() == hoy - timedelta(days=1):
        return "Ayer"
    return fecha.strftime("%d/%m/%Y")


class VentanaHistorial(ctk.CTkToplevel):
    def __init__(self, ventana):
        super().__init__(ventana)
        self.ventana = ventana
        self.modulo = adaptador_de(ventana).modulo
        self.limite = historial.TAMANO_PAGINA
        self.configure(fg_color=FONDO_CALCULADORA)
        self.title("Historial")
        self.geometry("980x600")
        self.minsize(760, 420)
        self.transient(ventana)
        self._crear_interfaz()
        self.actualizar()

        # Modal: evita editar el ejercicio por debajo. Si la ventana padre ya
        # era modal, recupera el control al cerrar.
        self._padre_modal = ventana.grab_current() is ventana
        self._trabajo = self.after(60, self._tomar_control)
        self.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.bind("<Escape>", lambda _evento: self.cerrar())
        self.bind("<Destroy>", self._al_destruir, add="+")

    def _tomar_control(self):
        self._trabajo = None
        try:
            self.grab_set()
            self.focus_force()
        except tk.TclError:
            pass

    def _al_destruir(self, evento):
        if evento.widget is self and self._trabajo is not None:
            try:
                self.after_cancel(self._trabajo)
            except tk.TclError:
                pass
            self._trabajo = None

    def cerrar(self):
        self.grab_release()
        self.ventana._ventana_historial = None
        self.destroy()
        if self._padre_modal:
            try:
                self.ventana.grab_set()
            except tk.TclError:
                pass

    def _crear_interfaz(self):
        secundario = dict(estilo_boton_secundario(), height=28)
        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.pack(fill="x", padx=15, pady=(12, 0))
        boton_volver = ctk.CTkButton(
            barra, text="← Volver al ejercicio", command=self.cerrar, **secundario
        )
        boton_volver.pack(side="left")

        cabecera = ctk.CTkFrame(self, **estilo_panel_contenedor())
        cabecera.pack(fill="x", padx=15, pady=10)
        self.titulo = ctk.CTkLabel(
            cabecera, text="", text_color=TEXTO_CLARO, font=("Segoe UI", 20, "bold")
        )
        self.titulo.pack(side="left", padx=12, pady=10)
        self.menu_filtro = ctk.CTkComboBox(
            cabecera,
            values=[ESTE_MODULO, TODOS],
            width=190,
            state="readonly",
            command=self._al_cambiar_filtro,
            **estilo_menu_desplegable(),
        )
        self.menu_filtro.set(ESTE_MODULO)
        self.menu_filtro.pack(side="right", padx=12)
        ctk.CTkLabel(cabecera, text="Mostrar:", text_color=TEXTO_CLARO).pack(side="right")

        # El pie se coloca antes que la lista para que nunca quede oculto.
        pie = ctk.CTkFrame(self, fg_color="transparent")
        pie.pack(side="bottom", fill="x", padx=15, pady=12)
        self.etiqueta_cantidad = ctk.CTkLabel(pie, text="", text_color=_GRIS)
        self.etiqueta_cantidad.pack(side="left")
        self.interruptor = ctk.CTkSwitch(
            pie,
            text="Guardar automáticamente",
            text_color=TEXTO_CLARO,
            progress_color=ACENTO,
            command=self._al_cambiar_guardado,
        )
        if preferencias.cargar()["historial_habilitado"]:
            self.interruptor.select()
        self.interruptor.pack(side="right", padx=(14, 0))
        self.boton_borrar_todo = ctk.CTkButton(
            pie, text="Borrar historial", command=self.borrar_todo, **secundario
        )
        self.boton_borrar_todo.pack(side="right", padx=4)
        self.boton_mas = ctk.CTkButton(
            pie, text="Ver más", width=90, command=self.ver_mas, **secundario
        )
        self.boton_mas.pack(side="right", padx=4)

        self.lista = ctk.CTkScrollableFrame(self, **estilo_panel_contenedor())
        self.lista.pack(fill="both", expand=True, padx=15)

    @property
    def filtro(self):
        return self.modulo if self.menu_filtro.get() == ESTE_MODULO else None

    def _al_cambiar_filtro(self, _valor=None):
        self.limite = historial.TAMANO_PAGINA
        self.actualizar()

    def _al_cambiar_guardado(self):
        preferencias.guardar(historial_habilitado=bool(self.interruptor.get()))

    def ver_mas(self):
        self.limite += historial.TAMANO_PAGINA
        self.actualizar()

    def actualizar(self):
        for widget in self.lista.winfo_children():
            widget.destroy()
        ejercicios = historial.listar(self.filtro, self.limite)
        total = historial.contar(self.filtro)
        self.titulo.configure(text=f"Historial · {self.filtro or TODOS}")
        self.boton_borrar_todo.configure(state="normal" if total else "disabled")
        self.boton_mas.configure(state="normal" if total > self.limite else "disabled")
        self.etiqueta_cantidad.configure(
            text=f"Mostrando {len(ejercicios)} de {total}" if total else ""
        )
        if not ejercicios:
            self._mostrar_vacio()
            return
        dia_anterior = None
        for ejercicio in ejercicios:
            dia = _dia(ejercicio["fecha"])
            if dia != dia_anterior:
                ctk.CTkLabel(
                    self.lista, text=dia, text_color=_GRIS, font=("Segoe UI", 12, "bold")
                ).pack(anchor="w", padx=8, pady=(6, 0))
                dia_anterior = dia
            self._crear_fila(ejercicio)

    def _mostrar_vacio(self):
        ctk.CTkLabel(
            self.lista,
            text="Todavía no hay ejercicios guardados",
            text_color=TEXTO_CLARO,
            font=("Segoe UI", 18, "bold"),
        ).pack(pady=(90, 6))
        ctk.CTkLabel(
            self.lista,
            text=(
                "Cada ejercicio que resuelva aparecerá aquí automáticamente."
                if self.interruptor.get()
                else "Active «Guardar automáticamente» para que aparezcan aquí."
            ),
            text_color=_GRIS,
            font=("Segoe UI", 14),
        ).pack()

    def _crear_fila(self, ejercicio):
        fila = ctk.CTkFrame(
            self.lista,
            fg_color="#1a1a1a",
            corner_radius=0,
            border_width=1,
            border_color=FONDO_PANEL,
        )
        fila.pack(fill="x", padx=6, pady=3)
        # Los botones primero: un texto largo se recorta, ellos no.
        propio = ejercicio["modulo"] == self.modulo
        ctk.CTkButton(
            fila,
            text="Borrar",
            width=70,
            command=lambda: self.borrar(ejercicio),
            **dict(estilo_boton_secundario(), height=28),
        ).pack(side="right", padx=8, pady=8)
        ctk.CTkButton(
            fila,
            text="Cargar",
            width=80,
            command=lambda: self.cargar(ejercicio),
            state="normal" if propio or _dashboard_de(self.ventana) else "disabled",
            **dict(estilo_boton_principal(), height=28),
        ).pack(side="right", padx=(8, 0))
        ctk.CTkLabel(
            fila,
            text=ejercicio["fecha"].strftime("%H:%M"),
            width=56,
            text_color=_GRIS,
            font=("Consolas", 13),
        ).pack(side="left", padx=(8, 0))
        textos = ctk.CTkFrame(fila, fg_color="transparent")
        textos.pack(side="left", fill="x", expand=True, padx=6, pady=4)
        titulo = ejercicio["tipo"]
        if self.filtro is None:
            titulo = f"{ejercicio['modulo']} · {titulo}"
        for texto, fuente in (
            (titulo, ("Segoe UI", 13, "bold")),
            (ejercicio["resultado"], ("Consolas", 13)),
        ):
            ctk.CTkLabel(
                textos, text=texto, width=10, height=20, anchor="w",
                text_color=TEXTO_CLARO, font=fuente,
            ).pack(fill="x")

    # ---------------------------------------------------------- acciones

    def cargar(self, ejercicio):
        ventana = self.ventana
        if ejercicio["modulo"] == self.modulo:
            if cargar_ejercicio(ventana, ejercicio):
                self.cerrar()
                return True
            return False
        self.cerrar()
        return abrir_en_su_modulo(ventana, ejercicio)

    def borrar(self, ejercicio):
        historial.borrar(ejercicio["id"])
        self.actualizar()

    def borrar_todo(self):
        alcance = (
            f"todos los ejercicios guardados de «{self.filtro}»"
            if self.filtro
            else "todos los ejercicios guardados de todos los módulos"
        )
        if messagebox.askyesno(
            "Borrar historial",
            f"Se borrarán {alcance}. Esta acción no se puede deshacer.\n\n"
            "¿Desea continuar?",
            icon="warning",
            parent=self,
        ):
            historial.borrar_todo(self.filtro)
            self._al_cambiar_filtro()
