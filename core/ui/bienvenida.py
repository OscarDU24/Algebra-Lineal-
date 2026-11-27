"""Centro de aprendizaje integrado y panel reutilizable de recorrido."""

import tkinter as tk
from tkinter import messagebox

from core.ui import preparacion
from core.ui.ctk_compat import ctk
from core.ui.recursos_imagenes import (
    CAPTURAS_FICHA,
    ICONOS_MODULO,
    cargar_imagen_ctk,
    nombre_variante_oscura,
)
from core.ui.tema import (
    ACENTO,
    FONDO_CALCULADORA,
    TEXTO_CLARO,
    estilo_boton_principal,
    estilo_boton_secundario,
    estilo_panel_contenedor,
)


MODULOS_APRENDIZAJE = (
    ("matriz", "Operaciones Básicas de Matrices", "matriz",
     "Resuelve sistemas lineales y calcula inversas paso a paso."),
    ("vector", "Operaciones Vectoriales", "vector",
     "Explora operaciones, productos y propiedades de vectores."),
    ("matricial", "Ecuaciones Matriciales", "matricial",
     "Trabaja con productos, ecuaciones y modelos matriciales."),
    ("sistemas", "Sistemas de Ecuaciones Lineales", "sistemas",
     "Resuelve sistemas y analiza independencia lineal."),
    ("limites", "Evaluación de Límites", "limites",
     "Estima límites con aproximaciones numéricas."),
    ("numerica", "Sistemas Numéricos", "numerica",
     "Convierte números entre bases y sistemas de numeración."),
    ("determinantes", "Determinantes y Factorización LU",
     "determinantes",
     "Calcula determinantes y revisa métodos de factorización."),
    ("metodos", "Métodos Numéricos", "biseccion",
     "Aproxima raíces y estudia métodos iterativos."),
)

OPERACIONES_TUTORIAL = {
    "matriz": ("Resolver sistema (Método Escalonado)",),
    "numerica": ("Decimal → Binario",),
    "metodos": ("Método de Bisección",),
}


class CentroAprendizaje(ctk.CTkFrame):
    """Permite elegir un módulo, consultar su introducción o ir a la app."""

    def __init__(
        self,
        master,
        al_comenzar=None,
        al_omitir=None,
        al_abrir_modulo=None,
        modo_preparacion=None,
    ):
        super().__init__(master, fg_color=FONDO_CALCULADORA)
        self._al_comenzar = al_comenzar
        self._al_omitir = al_omitir
        self._al_abrir_modulo = al_abrir_modulo
        self._modo_preparacion = (
            preparacion.requiere_preparacion()
            if modo_preparacion is None
            else modo_preparacion
        )
        self.var_mostrar_inicio = tk.BooleanVar(
            master=self,
            value=preparacion.mostrar_centro_al_iniciar(),
        )
        self._imagenes = {}
        self._columnas = 1
        self._ajuste_pendiente = None
        self._modulo = None
        self._mostrar_catalogo()

    def _limpiar_pagina(self):
        if self._ajuste_pendiente is not None:
            self.after_cancel(self._ajuste_pendiente)
            self._ajuste_pendiente = None
        for hijo in self.winfo_children():
            hijo.destroy()

    def destroy(self):
        if self._ajuste_pendiente is not None:
            try:
                self.after_cancel(self._ajuste_pendiente)
            except tk.TclError:
                pass
            self._ajuste_pendiente = None
        super().destroy()

    def _crear_marco_pagina(self):
        self._limpiar_pagina()
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self._scroll = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            scrollbar_fg_color="#111111",
            scrollbar_button_color=ACENTO,
            scrollbar_button_hover_color="#b30000",
        )
        self._scroll.pack(fill="both", expand=True, padx=14, pady=14)
        self._scroll.grid_columnconfigure(0, weight=1)
        self._pagina = ctk.CTkFrame(self._scroll, **estilo_panel_contenedor())
        self._pagina.grid(row=0, column=0, padx=8, pady=8, sticky="n")
        self._pagina.grid_columnconfigure(0, weight=1)
        self._scroll.bind(
            "<Configure>",
            self._al_redimensionar_scroll,
            add="+",
        )

    def _al_redimensionar_scroll(self, _evento):
        if self._ajuste_pendiente is None:
            self._ajuste_pendiente = self.after_idle(
                self._ajustar_layout_responsivo
            )

    def _ajustar_layout_responsivo(self):
        self._ajuste_pendiente = None
        ancho = self._scroll.winfo_width()
        if ancho <= 1:
            return
        ancho_pagina = max(320, min(1120, ancho - 36))
        if self._pagina.cget("width") != ancho_pagina:
            self._pagina.configure(width=ancho_pagina)
        if self._modulo is None and hasattr(self, "_rejilla"):
            self._reorganizar_tarjetas(ancho_pagina - 36)

    def _cargar_imagen(
        self, nombre, tamano_maximo, variante_oscura=None, recorte=None
    ):
        clave = (nombre, tamano_maximo, variante_oscura, recorte)
        if clave not in self._imagenes:
            self._imagenes[clave] = cargar_imagen_ctk(
                nombre,
                tamano_maximo,
                variante_oscura=variante_oscura,
                recorte=recorte,
            )
        return self._imagenes[clave]

    def _mostrar_catalogo(self):
        self._modulo = None
        self._crear_marco_pagina()
        pagina = self._pagina
        ctk.CTkLabel(
            pagina,
            text="Aprende a usar HeyAlgb",
            text_color=TEXTO_CLARO,
            font=("Impact", 34),
            anchor="w",
        ).grid(row=0, column=0, padx=24, pady=(20, 4), sticky="ew")
        ctk.CTkLabel(
            pagina,
            text="Elige una herramienta para conocerla o ábrela directamente.",
            text_color=TEXTO_CLARO,
            font=("Segoe UI", 15),
            anchor="w",
            wraplength=1000,
        ).grid(row=1, column=0, padx=24, pady=(0, 14), sticky="ew")
        fila_tarjetas = 2
        if self._modo_preparacion:
            estado = preparacion.cargar()
            completados = estado["progreso"]["modulos_completados"]
            nombres = {
                clave: titulo
                for clave, titulo, _ayuda, _descripcion in MODULOS_APRENDIZAJE
            }
            nombres_completados = [
                nombres[clave] for clave in completados if clave in nombres
            ]
            detalle = ", ".join(nombres_completados) or "Ninguno todavía"
            ctk.CTkLabel(
                pagina,
                text=(
                    f"Preparación inicial: {len(completados)}/"
                    f"{len(preparacion.MODULOS_REQUERIDOS)} módulos completados.\n"
                    f"Completados: {detalle}.\n"
                    "Puedes explorar las calculadoras; completa los tres "
                    "recorridos para habilitar el Dashboard."
                ),
                text_color=TEXTO_CLARO,
                font=("Segoe UI", 13),
                justify="left",
                anchor="w",
                wraplength=1000,
            ).grid(row=2, column=0, padx=24, pady=(0, 14), sticky="ew")
            fila_tarjetas = 3
        self._rejilla = ctk.CTkFrame(pagina, fg_color="transparent")
        self._rejilla.grid(
            row=fila_tarjetas,
            column=0,
            padx=18,
            pady=(0, 12),
            sticky="ew",
        )
        self._tarjetas = []
        for clave, titulo, ayuda, descripcion in MODULOS_APRENDIZAJE:
            tarjeta = ctk.CTkFrame(
                self._rejilla,
                width=320,
                height=238,
                **estilo_panel_contenedor(),
            )
            tarjeta.grid_propagate(False)
            icono = ICONOS_MODULO[clave]
            imagen = self._cargar_imagen(
                icono,
                (72, 72),
                variante_oscura=nombre_variante_oscura(icono),
            )
            ctk.CTkLabel(
                tarjeta,
                text="",
                image=imagen,
                width=72,
                height=72,
            ).grid(row=0, column=0, columnspan=2, padx=12, pady=(10, 2))
            ctk.CTkLabel(
                tarjeta,
                text=titulo,
                text_color=TEXTO_CLARO,
                font=("Segoe UI", 15, "bold"),
                justify="center",
                wraplength=280,
            ).grid(row=1, column=0, columnspan=2, padx=12, pady=(0, 4), sticky="ew")
            ctk.CTkLabel(
                tarjeta,
                text=descripcion,
                text_color=TEXTO_CLARO,
                font=("Segoe UI", 12),
                justify="center",
                wraplength=280,
            ).grid(row=2, column=0, columnspan=2, padx=12, pady=(0, 8), sticky="ew")
            ctk.CTkButton(
                tarjeta,
                text="Conocer",
                command=lambda item=clave: self._mostrar_modulo(item),
                **estilo_boton_secundario(),
            ).grid(row=3, column=0, padx=(10, 4), pady=(0, 10), sticky="ew")
            ctk.CTkButton(
                tarjeta,
                text="Ir a la calculadora",
                command=lambda item=clave: self._abrir_modulo(item),
                **estilo_boton_principal(),
            ).grid(row=3, column=1, padx=(4, 10), pady=(0, 10), sticky="ew")
            tarjeta.grid_columnconfigure(0, weight=1)
            tarjeta.grid_columnconfigure(1, weight=1)
            self._tarjetas.append((clave, tarjeta))

        acciones = ctk.CTkFrame(pagina, fg_color="transparent")
        acciones.grid(
            row=fila_tarjetas + 1,
            column=0,
            padx=24,
            pady=(0, 20),
            sticky="ew",
        )
        self._check_mostrar_inicio = ctk.CTkCheckBox(
            acciones,
            text="Mostrar esta pantalla al iniciar",
            variable=self.var_mostrar_inicio,
            command=self._guardar_preferencia,
            text_color=TEXTO_CLARO,
            fg_color=ACENTO,
            hover_color="#b30000",
            state="disabled" if self._modo_preparacion else "normal",
        )
        self._check_mostrar_inicio.pack(side="left", pady=6)
        self._boton_menu = ctk.CTkButton(
            acciones,
            text="Ir al menú principal",
            command=self.omitir,
            state="disabled" if self._modo_preparacion else "normal",
            **estilo_boton_secundario(),
        )
        self._boton_menu.pack(side="right", pady=6)
        self._reorganizar_tarjetas(1120)
    def _reorganizar_tarjetas(self, ancho):
        columnas = max(1, min(3, (ancho + 14) // 334))
        if columnas == self._columnas and all(
            tarjeta.winfo_manager() == "grid" for _, tarjeta in self._tarjetas
        ):
            return
        self._columnas = columnas
        for columna in range(3):
            self._rejilla.grid_columnconfigure(
                columna, weight=1 if columna < columnas else 0
            )
        for indice, (_clave, tarjeta) in enumerate(self._tarjetas):
            tarjeta.grid(
                row=indice // columnas,
                column=indice % columnas,
                padx=6,
                pady=6,
                sticky="nsew",
            )

    def _mostrar_modulo(self, clave):
        from core.ui.ayuda import CONTENIDO

        modulo = next(item for item in MODULOS_APRENDIZAJE if item[0] == clave)
        contenido = CONTENIDO[modulo[2]]
        self._modulo = modulo
        self._crear_marco_pagina()
        pagina = self._pagina
        ctk.CTkButton(
            pagina,
            text="← Volver",
            command=self._mostrar_catalogo,
            **estilo_boton_secundario(),
        ).grid(row=0, column=0, padx=24, pady=(18, 8), sticky="w")
        ctk.CTkLabel(
            pagina,
            text=modulo[1],
            text_color=TEXTO_CLARO,
            font=("Impact", 30),
            anchor="w",
        ).grid(row=1, column=0, padx=24, pady=(0, 12), sticky="ew")
        informacion = ctk.CTkFrame(pagina, fg_color="transparent")
        informacion.grid(row=2, column=0, padx=24, pady=(0, 12), sticky="ew")
        informacion.grid_columnconfigure(0, weight=1)
        capturas = CAPTURAS_FICHA.get(clave, {})
        fila = 0
        for titulo, texto, nombre_captura in (
            (
                "Para qué sirve",
                contenido["para_que"],
                None,
            ),
            (
                "Qué necesitas",
                contenido["datos"] + "\n" + contenido["formatos"],
                "datos",
            ),
            ("Ejemplo", contenido["ejemplo"], "ejemplo"),
            ("Qué interpretarás", contenido["salida"], None),
        ):
            ctk.CTkLabel(
                informacion,
                text=titulo,
                text_color=ACENTO,
                font=("Segoe UI", 15, "bold"),
                anchor="w",
            ).grid(row=fila, column=0, pady=(8, 2), sticky="ew")
            fila += 1
            ctk.CTkLabel(
                informacion,
                text=texto,
                text_color=TEXTO_CLARO,
                font=("Segoe UI", 13),
                justify="left",
                anchor="w",
                wraplength=1000,
            ).grid(row=fila, column=0, sticky="ew")
            fila += 1
            if nombre_captura is not None and nombre_captura in capturas:
                recurso, recorte = capturas[nombre_captura]
                imagen = self._cargar_imagen(
                    recurso,
                    (920, 360),
                    recorte=recorte,
                )
                if imagen is not None:
                    ctk.CTkLabel(
                        informacion,
                        text="",
                        image=imagen,
                    ).grid(
                        row=fila,
                        column=0,
                        padx=(0, 8),
                        pady=(8, 4),
                        sticky="w",
                    )
                    fila += 1

        acciones = ctk.CTkFrame(pagina, fg_color="transparent")
        acciones.grid(row=3, column=0, padx=24, pady=(8, 20), sticky="ew")
        operaciones = OPERACIONES_TUTORIAL.get(clave)
        if operaciones:
            self._operacion_var = ctk.StringVar(
                value="Selecciona una operación"
            )
            self._selector_operacion = ctk.CTkOptionMenu(
                acciones,
                values=list(operaciones),
                variable=self._operacion_var,
                command=lambda _valor: self._actualizar_boton_tutorial(),
                width=230,
                **self._estilo_selector(),
            )
            self._selector_operacion.pack(side="left", padx=(0, 8))
            self._boton_tutorial = ctk.CTkButton(
                acciones,
                text="Comenzar tutorial",
                command=self.comenzar,
                state="disabled",
                **estilo_boton_principal(),
            )
            self._boton_tutorial.pack(side="left", padx=(0, 8))
        else:
            ctk.CTkLabel(
                acciones,
                text="Recorrido guiado pendiente",
                text_color=TEXTO_CLARO,
                font=("Segoe UI", 13, "italic"),
            ).pack(side="left", padx=(0, 12))
        ctk.CTkButton(
            acciones,
            text="Ir a la calculadora",
            command=lambda: self._abrir_modulo(clave),
            **estilo_boton_secundario(),
        ).pack(side="right")

    @staticmethod
    def _estilo_selector():
        from core.ui.tema import estilo_menu_desplegable

        estilo = estilo_menu_desplegable()
        estilo.pop("border_width", None)
        estilo.pop("border_color", None)
        return estilo

    def _actualizar_boton_tutorial(self):
        if hasattr(self, "_boton_tutorial"):
            operaciones = OPERACIONES_TUTORIAL.get(
                self._modulo[0] if self._modulo else None, ()
            )
            habilitado = self._operacion_var.get() in operaciones
            self._boton_tutorial.configure(
                state="normal" if habilitado else "disabled"
            )

    def _guardar_preferencia(self):
        if self._modo_preparacion or preparacion.requiere_preparacion():
            return False
        guardada = preparacion.guardar_preferencia(
            bool(self.var_mostrar_inicio.get())
        )
        if not guardada:
            messagebox.showwarning(
                "Preferencia no guardada",
                "No se pudo guardar la preferencia de inicio en la carpeta "
                "de configuración del usuario.",
                parent=self,
            )
            self.var_mostrar_inicio.set(
                preparacion.mostrar_centro_al_iniciar()
            )
        return guardada

    def _abrir_modulo(self, clave):
        self._guardar_preferencia()
        self._cerrar_y_continuar(self._al_abrir_modulo, clave)

    def comenzar(self, _evento=None):
        if self._modulo is None:
            return
        modulo = self._modulo[0]
        operacion = self._operacion_var.get()
        if operacion in OPERACIONES_TUTORIAL.get(modulo, ()):
            self._cerrar_y_continuar(
                self._al_comenzar, modulo, operacion
            )

    def omitir(self):
        if self._modo_preparacion or preparacion.requiere_preparacion():
            return
        self._cerrar_y_continuar(self._al_omitir)

    def _cerrar_y_continuar(self, continuar, *argumentos):
        self._guardar_preferencia()
        raiz = self.master
        if getattr(raiz, "_guia_bienvenida", None) is self:
            raiz._guia_bienvenida = None
        self.destroy()
        if continuar is not None:
            continuar(*argumentos)


GuiaBienvenida = CentroAprendizaje


class PanelRecorrido(ctk.CTkFrame):
    """Panel lateral breve reutilizable en el Dashboard y la herramienta."""

    def __init__(self, master, anterior, salir, siguiente):
        super().__init__(master, width=360, **estilo_panel_contenedor())
        self._anterior = anterior
        self._salir = salir
        self._siguiente = siguiente
        self.pack_propagate(False)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self.progreso = ctk.CTkLabel(
            self,
            text="",
            text_color=ACENTO,
            font=("Segoe UI", 13, "bold"),
        )
        self.progreso.grid(row=0, column=0, padx=18, pady=(20, 6), sticky="w")
        self.titulo = ctk.CTkLabel(
            self,
            text="",
            text_color=TEXTO_CLARO,
            font=("Impact", 24),
            justify="left",
            anchor="w",
            wraplength=250,
        )
        self.titulo.grid(row=1, column=0, padx=18, pady=(0, 12), sticky="new")
        self.descripcion = ctk.CTkLabel(
            self,
            text="",
            text_color=TEXTO_CLARO,
            font=("Segoe UI", 14),
            justify="left",
            anchor="nw",
            wraplength=250,
        )
        self.descripcion.grid(
            row=2, column=0, padx=18, pady=(0, 18), sticky="nsew"
        )

        acciones = ctk.CTkFrame(self, fg_color="transparent")
        acciones.grid(row=3, column=0, padx=12, pady=(0, 14), sticky="ew")
        acciones.grid_columnconfigure(0, weight=1)
        acciones.grid_columnconfigure(1, weight=1)
        self._acciones_paso = acciones
        self.boton_anterior = ctk.CTkButton(
            acciones,
            text="← Anterior",
            command=self._anterior,
            width=88,
            **estilo_boton_secundario(),
        )
        self.boton_anterior.grid(row=0, column=0, padx=3, sticky="ew")
        ctk.CTkButton(
            acciones,
            text="Salir del recorrido",
            command=self._salir,
            width=120,
            **estilo_boton_secundario(),
        ).grid(row=1, column=0, columnspan=2, padx=3, pady=(8, 0), sticky="ew")
        self.boton_siguiente = ctk.CTkButton(
            acciones,
            text="Siguiente →",
            command=self._siguiente,
            width=94,
            **estilo_boton_principal(),
        )
        self.boton_siguiente.grid(row=0, column=1, padx=3, sticky="ew")
        self._acciones_fin = ctk.CTkFrame(self, fg_color="transparent")
        self._acciones_fin.grid(
            row=4, column=0, padx=12, pady=(0, 14), sticky="ew"
        )
        self._acciones_fin.grid_remove()
        self._botones_fin = {}
        for fila, (clave, texto) in enumerate(
            (
                ("usar", "Usar esta herramienta"),
                ("otro", "Elegir otro tutorial"),
                ("menu", "Ir al menú principal"),
            )
        ):
            boton = ctk.CTkButton(
                self._acciones_fin,
                text=texto,
                command=lambda opcion=clave: self._acciones_fin_callback(opcion),
                **(
                    estilo_boton_principal()
                    if clave == "usar"
                    else estilo_boton_secundario()
                ),
            )
            boton.grid(row=fila, column=0, padx=3, pady=3, sticky="ew")
            self._botones_fin[clave] = boton
        self._acciones_fin.grid_columnconfigure(0, weight=1)
        self._callbacks_fin = {}
        self.bind("<Configure>", self._ajustar_texto, add="+")

    def mostrar(
        self,
        paso,
        total,
        titulo,
        descripcion,
        *,
        anterior_habilitado,
        siguiente_habilitado,
        siguiente_texto="Siguiente →",
    ):
        self.progreso.configure(text=f"Paso {paso} de {total}")
        self.titulo.configure(text=titulo)
        self.descripcion.configure(text=descripcion)
        self._acciones_fin.grid_remove()
        self._acciones_paso.grid()
        self.boton_anterior.configure(
            state="normal" if anterior_habilitado else "disabled"
        )
        self.boton_siguiente.configure(
            text=siguiente_texto,
            state="normal" if siguiente_habilitado else "disabled",
        )

    def mostrar_fin(self, *, usar=None, otro=None, menu=None):
        self.progreso.configure(text="Recorrido completado")
        self.titulo.configure(text="¿Qué quieres hacer ahora?")
        self.descripcion.configure(
            text="El resultado permanece disponible mientras uses esta herramienta."
        )
        self.boton_anterior.configure(state="disabled")
        self.boton_siguiente.configure(state="disabled")
        self._acciones_paso.grid_remove()
        self._callbacks_fin = {
            "usar": usar,
            "otro": otro,
            "menu": menu,
        }
        self._acciones_fin.grid()

    def _acciones_fin_callback(self, opcion):
        callback = self._callbacks_fin.get(opcion)
        if callback is not None:
            callback()

    def _ajustar_texto(self, evento):
        ancho_texto = max(220, evento.width - 44)
        self.titulo.configure(wraplength=ancho_texto)
        self.descripcion.configure(wraplength=ancho_texto)


def abrir_bienvenida(
    raiz,
    al_comenzar=None,
    al_omitir=None,
    al_abrir_modulo=None,
):
    """Muestra el centro integrado dentro de ``raiz`` o reutiliza el existente."""
    guia = getattr(raiz, "_guia_bienvenida", None)
    if guia is not None and guia.winfo_exists():
        if al_comenzar is not None:
            guia._al_comenzar = al_comenzar
        if al_omitir is not None:
            guia._al_omitir = al_omitir
        if al_abrir_modulo is not None:
            guia._al_abrir_modulo = al_abrir_modulo
        return guia
    guia = CentroAprendizaje(
        raiz,
        al_comenzar,
        al_omitir,
        al_abrir_modulo,
        modo_preparacion=preparacion.requiere_preparacion(),
    )
    guia.pack(fill="both", expand=True)
    raiz._guia_bienvenida = guia
    return guia


def mostrar_bienvenida_si_corresponde(
    raiz,
    al_comenzar=None,
    al_omitir=None,
    al_abrir_modulo=None,
):
    """Muestra el centro si hay preparación pendiente o se solicitó al inicio."""
    if not (
        preparacion.requiere_preparacion()
        or preparacion.mostrar_centro_al_iniciar()
    ):
        return None
    return abrir_bienvenida(
        raiz, al_comenzar, al_omitir, al_abrir_modulo
    )
