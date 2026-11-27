"""Control compartido del ciclo de vida y la navegación de un recorrido."""

import tkinter as tk

from core.ui import preparacion


class ControladorRecorrido:
    """Coordina una definición de recorrido con el Dashboard y la vista real."""

    def __init__(self, dashboard):
        self.dashboard = dashboard
        self.definicion = None
        self.activo = False
        self.estado = None
        self.ventana = None
        self.calculado = False
        self.copiado = False
        self.zoom = False
        self.resultado = None
        self.volviendo_anterior = False
        self._accion_al_cerrar = None

    def iniciar(self, definicion):
        if self.activo or self.dashboard.ventana_activa is not None:
            return False
        from core.ui.bienvenida import PanelRecorrido

        self.definicion = definicion
        self.activo = True
        self.calculado = False
        self.copiado = False
        self.zoom = False
        self.resultado = None
        self.estado = definicion.estado_inicial
        self.dashboard.root.config(menu="")
        self.dashboard._recorrido_panel = PanelRecorrido(
            self.dashboard.root,
            anterior=self.anterior,
            salir=self.salir,
            siguiente=self.siguiente,
        )
        self.dashboard._mostrar_layout_recorrido()
        self.dashboard._resaltar_tarjeta(definicion.tarjeta)
        self.mostrar(definicion.estado_inicial)
        return True

    def mostrar(self, estado):
        if not self.activo:
            return
        self.estado = estado
        contenido = self.definicion.contenido(estado, self)
        ventana = self.ventana
        if ventana is not None:
            try:
                if ventana.winfo_exists():
                    ventana.aplicar_paso_recorrido(estado, contenido)
                    return
            except tk.TclError:
                self.ventana = None
        panel = self.dashboard._recorrido_panel
        if panel is not None:
            panel.mostrar(
                contenido["paso"],
                contenido["total"],
                contenido["titulo"],
                contenido["descripcion"],
                anterior_habilitado=contenido["anterior"],
                siguiente_habilitado=contenido["siguiente"],
            )

    def vista_abierta(self, ventana):
        if not self.activo:
            return
        self.ventana = ventana
        if self.dashboard._recorrido_panel is not None:
            self.dashboard._recorrido_panel.pack_forget()
        self.mostrar(self.definicion.estado_vista_abierta)

    def ejemplo_cargado(self):
        estados_permitidos = {self.definicion.estado_ejemplo}
        if getattr(self.definicion, "permitir_recargar_ejemplo", False):
            estados_permitidos.update(
                {
                    self.definicion.estado_campos,
                    self.definicion.estado_calculo,
                }
            )
        if self.activo and self.estado in estados_permitidos:
            self.calculado = False
            self.copiado = False
            self.resultado = None
            self.mostrar(
                getattr(self.definicion, "estado_campos", "campos")
            )

    def ejemplo_no_esperado(self):
        if not self.activo:
            return
        self.mostrar(self.definicion.estado_ejemplo)
        self._actualizar_descripcion(
            self.definicion.mensaje_ejemplo_incorrecto
        )

    def calculo_no_esperado(self):
        if not self.activo:
            return
        self.mostrar(self.definicion.estado_calculo)
        self._actualizar_descripcion(
            self.definicion.mensaje_calculo_incorrecto
        )

    def calculo_completado(self, resultado):
        if not self.activo or self.estado != self.definicion.estado_calculo:
            return
        validar = getattr(self.definicion, "validar_resultado", None)
        if validar is not None and not validar(self.ventana, resultado):
            self.calculo_no_esperado()
            return
        self.calculado = True
        self.resultado = resultado
        self.mostrar("resultado")

    def copia_completada(self):
        if not self.activo or self.estado != "copiar":
            return
        self.copiado = True
        self.mostrar("zoom")

    def zoom_cambiado(self, nivel):
        if not self.activo or self.estado != "zoom" or nivel == 100:
            return
        if not self.calculado or not self.copiado:
            return
        modulo = self.definicion.modulo_id
        if not preparacion.registrar_modulo_completado(modulo):
            self._actualizar_descripcion(
                "No se pudo guardar el progreso. Comprueba el espacio y los "
                "permisos de la carpeta de configuración e inténtalo de nuevo."
            )
            return
        self.zoom = True
        self.finalizar()

    def siguiente(self):
        if not self.activo:
            return
        if not self.definicion.validar_avance(self.estado, self.ventana):
            self._actualizar_descripcion(
                self.definicion.mensaje_datos_incorrectos
            )
            return
        siguiente = self.definicion.siguiente(self.estado)
        if siguiente is None:
            return
        if siguiente in {"resultado", "copiar"} and not self.calculado:
            return
        if siguiente == "zoom" and not self.copiado:
            return
        self.mostrar(siguiente)

    def anterior(self):
        if not self.activo:
            if self.dashboard._recorrido_panel is not None:
                self.dashboard._mostrar_layout_normal()
            return
        anterior = self.definicion.anterior(self.estado)
        if self.estado == self.definicion.estado_vista_abierta:
            ventana = self.ventana
            if ventana is None:
                return
            self.volviendo_anterior = True
            if not ventana.volver():
                self.volviendo_anterior = False
                return
            self.volviendo_anterior = False
            self.ventana = None
            if preparacion.requiere_preparacion():
                self.salir()
                return
            self.dashboard._mostrar_layout_recorrido()
            self.mostrar(self.definicion.estado_inicial)
        elif anterior is not None:
            self.mostrar(anterior)

    def ventana_cerrada(self, ventana):
        if self.ventana is not ventana:
            return
        self.ventana = None
        if self.volviendo_anterior:
            return
        accion = self._accion_al_cerrar
        self._accion_al_cerrar = None
        if self.activo:
            self.salir()
        if accion == "otro":
            self.dashboard.abrir_guia()

    def finalizar(self):
        self.activo = False
        self.estado = "fin"
        if not preparacion.requiere_preparacion():
            self.dashboard._ficha_retorno = None
        self.dashboard.root.config(menu=self.dashboard.menu_bar)
        self.dashboard._resaltar_tarjeta(None)
        if self.dashboard._recorrido_panel is not None:
            self.dashboard._recorrido_panel.destroy()
            self.dashboard._recorrido_panel = None
        ventana = self.ventana
        if ventana is not None:
            ventana.terminar_recorrido(
                usar=self.usar_herramienta,
                otro=self.elegir_otro_tutorial,
                menu=self.ir_al_menu,
            )
            if preparacion.requiere_preparacion():
                ventana.panel_recorrido._botones_fin["menu"].configure(
                    state="disabled"
                )
                ventana.panel_recorrido.descripcion.configure(
                    text=(
                        "Completa recorridos de tres módulos distintos para "
                        "habilitar el Dashboard. Puedes seguir usando esta "
                        "herramienta o elegir otro tutorial."
                    )
                )

    def salir(self):
        if not self.activo:
            if self.dashboard._recorrido_panel is not None:
                self.dashboard._mostrar_layout_normal()
            return
        ventana = self.ventana
        self.activo = False
        self.estado = None
        self.ventana = None
        self.dashboard.root.config(menu=self.dashboard.menu_bar)
        self.dashboard._resaltar_tarjeta(None)
        if ventana is not None:
            try:
                if ventana.winfo_exists():
                    ventana.desactivar_recorrido()
                    self.dashboard._mostrar_layout_normal()
                    if preparacion.requiere_preparacion():
                        self.dashboard._ficha_retorno = (
                            self.definicion.modulo_id
                        )
                    return
            except tk.TclError:
                pass
        self.dashboard._mostrar_layout_normal()
        if preparacion.requiere_preparacion():
            self.dashboard.volver_a_preparacion(
                self.definicion.modulo_id
            )

    def usar_herramienta(self):
        if not preparacion.requiere_preparacion():
            self.dashboard._ficha_retorno = None
        ventana = self.ventana
        self.ventana = None
        if ventana is not None:
            ventana.cerrar_panel_fin_recorrido()

    def elegir_otro_tutorial(self):
        self.dashboard._ficha_retorno = None
        self._cerrar_vista("otro")

    def ir_al_menu(self):
        if preparacion.requiere_preparacion():
            return
        self.dashboard._ficha_retorno = None
        self._cerrar_vista("menu")

    def _cerrar_vista(self, accion):
        ventana = self.ventana
        if ventana is None:
            self.dashboard._mostrar_layout_normal()
            if accion == "otro":
                self.dashboard.abrir_guia()
            return
        self._accion_al_cerrar = accion
        if not ventana.volver():
            self._accion_al_cerrar = None

    def _actualizar_descripcion(self, texto):
        ventana = self.ventana
        if ventana is not None and ventana.panel_recorrido is not None:
            ventana.panel_recorrido.descripcion.configure(text=texto)
