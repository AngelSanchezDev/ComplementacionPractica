"""Vista: generar reportes e informes en PDF, con filtros segun el documento elegido."""

import os
from datetime import date, timedelta
from tkinter import filedialog

import customtkinter as ctk

from validator_app.controllers.reportes_controller import ReportesController
from validator_app.models.errors import ValidationError
from validator_app.views import theme

TODOS = "Todos"


class ReportesView(ctk.CTkFrame):
    def __init__(self, master, controller: ReportesController):
        super().__init__(master, fg_color="transparent")
        self.controller = controller
        self.documentos = controller.documentos()
        self.claves = list(self.documentos)

        ctk.CTkLabel(self, text="Reportes e informes", font=theme.FUENTE_TITULO).grid(
            row=0, column=0, sticky="w", pady=(0, 8)
        )
        ctk.CTkLabel(
            self,
            text="Un reporte presenta datos directos; el informe añade gráfico y conclusiones.",
            font=theme.FUENTE_SUBTITULO, text_color="gray60", wraplength=560, justify="left",
        ).grid(row=1, column=0, sticky="w", pady=(0, 16))

        ctk.CTkLabel(self, text="Documento", font=theme.FUENTE_ETIQUETA).grid(
            row=2, column=0, sticky="w"
        )
        self.documento_var = ctk.StringVar(value=self.documentos[self.claves[0]])
        ctk.CTkOptionMenu(
            self, values=list(self.documentos.values()), variable=self.documento_var,
            command=self._cambiar_documento, width=340,
        ).grid(row=3, column=0, sticky="w", pady=(2, 12))

        self.frame_filtros = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_filtros.grid(row=4, column=0, sticky="w")

        self.riesgo_var = ctk.StringVar(value=TODOS)
        self.menu_riesgo = ctk.CTkOptionMenu(
            self.frame_filtros, values=[TODOS, *controller.niveles_riesgo()],
            variable=self.riesgo_var, width=200,
        )
        self.lbl_riesgo = ctk.CTkLabel(
            self.frame_filtros, text="Nivel de riesgo", font=theme.FUENTE_ETIQUETA
        )

        hoy = date.today()
        self.desde_var = ctk.StringVar(value=f"{hoy - timedelta(days=30):%Y-%m-%d}")
        self.hasta_var = ctk.StringVar(value=f"{hoy:%Y-%m-%d}")
        self.lbl_fechas = ctk.CTkLabel(
            self.frame_filtros, text="Desde / Hasta (AAAA-MM-DD)", font=theme.FUENTE_ETIQUETA
        )
        self.entrada_desde = ctk.CTkEntry(
            self.frame_filtros, textvariable=self.desde_var, width=130
        )
        self.entrada_hasta = ctk.CTkEntry(
            self.frame_filtros, textvariable=self.hasta_var, width=130
        )

        ctk.CTkButton(
            self, text="Generar PDF", width=160, height=theme.ALTO_BOTON, font=theme.FUENTE_BOTON,
            command=self._generar,
        ).grid(row=5, column=0, sticky="w", pady=(20, 8))

        self.lbl_mensaje = ctk.CTkLabel(
            self, text="", font=theme.FUENTE_SUBTITULO, wraplength=560, justify="left"
        )
        self.lbl_mensaje.grid(row=6, column=0, sticky="w")

        self.columnconfigure(0, weight=1)
        self._cambiar_documento(self.documento_var.get())

    def _clave_actual(self) -> str:
        titulo = self.documento_var.get()
        return next(c for c in self.claves if self.documentos[c] == titulo)

    def _cambiar_documento(self, _titulo):
        for widget in self.frame_filtros.winfo_children():
            widget.grid_forget()
        clave = self._clave_actual()
        if clave == "clientes":
            self.lbl_riesgo.grid(row=0, column=0, sticky="w")
            self.menu_riesgo.grid(row=1, column=0, sticky="w", pady=(2, 0))
        elif clave == "validaciones":
            self.lbl_fechas.grid(row=0, column=0, columnspan=2, sticky="w")
            self.entrada_desde.grid(row=1, column=0, sticky="w", pady=(2, 0))
            self.entrada_hasta.grid(row=1, column=1, sticky="w", padx=(8, 0), pady=(2, 0))
        self._mensaje("")

    def _mensaje(self, texto: str, error: bool = False):
        self.lbl_mensaje.configure(text=texto, text_color="#e5484d" if error else "#30a46c")

    def _generar(self):
        clave = self._clave_actual()
        ruta = filedialog.asksaveasfilename(
            title="Guardar documento", defaultextension=".pdf",
            initialfile=self.controller.nombre_sugerido(clave),
            filetypes=[("PDF", "*.pdf")],
        )
        if not ruta:
            return
        nivel = self.riesgo_var.get()
        try:
            filas = self.controller.generar(
                clave, ruta, None if nivel == TODOS else nivel,
                self.desde_var.get(), self.hasta_var.get(),
            )
        except ValidationError as exc:
            self._mensaje(str(exc), error=True)
            return
        except PermissionError:
            self._mensaje("No se pudo escribir el archivo. Ciérralo si está abierto.", error=True)
            return
        self._mensaje(f"Documento generado ({filas} fila(s)): {ruta}")
        os.startfile(ruta)
