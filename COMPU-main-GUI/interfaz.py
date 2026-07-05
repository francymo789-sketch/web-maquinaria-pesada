"""Ventana principal grafica del sistema."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from interfaces.interfaz_correctivo import abrir_interfaz_correctivo
from interfaces.interfaz_equipos import abrir_interfaz_equipos
from interfaces.interfaz_preventivo import abrir_interfaz_preventivo
from interfaces.interfaz_reportes import abrir_interfaz_reportes
from interfaces.interfaz_stock import abrir_interfaz_stock
from interfaces.utilidades_interfaz import centrar_ventana, configurar_estilos


class AplicacionMaquinaria:
    def __init__(self) -> None:
        self.raiz = tk.Tk()
        self.raiz.title("SISTEMA DE GESTION DE MAQUINARIA")
        self.raiz.minsize(900, 600)
        centrar_ventana(self.raiz, 900, 600)
        configurar_estilos()
        self.ventanas: dict[str, tk.Toplevel] = {}
        self._crear_contenido()
        self.raiz.protocol("WM_DELETE_WINDOW", self.cerrar)

    def _crear_contenido(self) -> None:
        principal = ttk.Frame(self.raiz, padding=18)
        principal.pack(fill="both", expand=True)

        encabezado = ttk.Label(
            principal,
            text="SISTEMA DE GESTION DE MAQUINARIA",
            style="Titulo.TLabel",
        )
        encabezado.pack(fill="x", pady=(0, 18))

        cuerpo = ttk.Frame(principal)
        cuerpo.pack(fill="both", expand=True)
        cuerpo.columnconfigure(1, weight=1)
        cuerpo.rowconfigure(0, weight=1)

        menu = ttk.LabelFrame(cuerpo, text="Modulos", padding=12)
        menu.grid(row=0, column=0, sticky="ns", padx=(0, 16))

        botones = (
            ("Gestion de equipos", "equipos", abrir_interfaz_equipos),
            ("Mantenimiento preventivo", "preventivo", abrir_interfaz_preventivo),
            ("Mantenimiento correctivo", "correctivo", abrir_interfaz_correctivo),
            ("Inventario de repuestos", "stock", abrir_interfaz_stock),
            ("Reportes", "reportes", abrir_interfaz_reportes),
        )
        for texto, clave, funcion in botones:
            ttk.Button(
                menu,
                text=texto,
                width=28,
                command=lambda c=clave, f=funcion: self.abrir_modulo(c, f),
            ).pack(fill="x", pady=5)
        ttk.Button(menu, text="Salir", width=28, command=self.cerrar).pack(fill="x", pady=(24, 5))

        bienvenida = ttk.Frame(cuerpo, padding=24)
        bienvenida.grid(row=0, column=1, sticky="nsew")
        ttk.Label(
            bienvenida,
            text="Seleccione un modulo para comenzar.",
            style="Subtitulo.TLabel",
        ).pack(anchor="w")
        ttk.Label(
            bienvenida,
            text=(
                "La interfaz trabaja con los mismos archivos JSON del sistema y "
                "mantiene disponible la version por consola en main_consola.py."
            ),
            wraplength=560,
        ).pack(anchor="w", pady=12)

    def abrir_modulo(self, clave: str, funcion_apertura) -> None:
        ventana = self.ventanas.get(clave)
        if ventana is not None and ventana.winfo_exists():
            ventana.lift()
            ventana.focus_force()
            return
        ventana = funcion_apertura(self.raiz)
        self.ventanas[clave] = ventana

    def cerrar(self) -> None:
        if messagebox.askyesno("Confirmar salida", "Desea cerrar el sistema?"):
            self.raiz.destroy()

    def ejecutar(self) -> None:
        self.raiz.mainloop()


def iniciar_interfaz() -> None:
    AplicacionMaquinaria().ejecutar()


if __name__ == "__main__":
    iniciar_interfaz()
