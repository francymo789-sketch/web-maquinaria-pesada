"""Interfaz grafica para mantenimiento preventivo."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

import preventivo
from interfaces.utilidades_interfaz import (
    centrar_ventana,
    confirmar,
    crear_tabla,
    fecha_a_iso,
    fecha_a_pantalla,
    limpiar_treeview,
    mostrar_error,
    mostrar_info,
    validar_float,
)


ESTADOS_PANTALLA = ("Programado", "En proceso", "Finalizado", "Cancelado")


def _estado_modulo(estado: str | None) -> str | None:
    if estado in (None, ""):
        return None
    return "Completado" if estado == "Finalizado" else estado


def _estado_pantalla(estado: object) -> str:
    return "Finalizado" if estado == "Completado" else str(estado or "")


def abrir_interfaz_preventivo(maestro) -> tk.Toplevel:
    return VentanaPreventivo(maestro)


class VentanaPreventivo(tk.Toplevel):
    def __init__(self, maestro) -> None:
        super().__init__(maestro)
        self.title("Mantenimiento preventivo")
        centrar_ventana(self, 1050, 650)
        self.variables = {
            "codigo_mantenimiento": tk.StringVar(),
            "codigo_equipo": tk.StringVar(),
            "fecha_programada": tk.StringVar(),
            "tipo_servicio": tk.StringVar(),
            "descripcion": tk.StringVar(),
            "responsable": tk.StringVar(),
            "costo": tk.StringVar(value="0"),
            "estado": tk.StringVar(),
            "fecha_realizada": tk.StringVar(),
            "observaciones": tk.StringVar(),
        }
        self._crear_formulario()
        self._crear_tabla()
        self.listar()

    def _crear_formulario(self) -> None:
        contenedor = ttk.Frame(self, padding=14)
        contenedor.pack(fill="x")
        formulario = ttk.LabelFrame(contenedor, text="Datos del mantenimiento preventivo", padding=12)
        formulario.pack(fill="x")

        campos = (
            ("Codigo mantenimiento", "codigo_mantenimiento"),
            ("Codigo equipo", "codigo_equipo"),
            ("Fecha programada", "fecha_programada"),
            ("Tipo servicio", "tipo_servicio"),
            ("Descripcion", "descripcion"),
            ("Responsable", "responsable"),
            ("Costo", "costo"),
            ("Fecha realizada", "fecha_realizada"),
            ("Observaciones", "observaciones"),
        )
        for indice, (etiqueta, clave) in enumerate(campos):
            fila = indice // 3
            columna = (indice % 3) * 2
            ttk.Label(formulario, text=etiqueta).grid(row=fila, column=columna, sticky="w", padx=5, pady=5)
            ttk.Entry(formulario, textvariable=self.variables[clave], width=28).grid(
                row=fila, column=columna + 1, sticky="ew", padx=5, pady=5
            )
        ttk.Label(formulario, text="Estado").grid(row=3, column=0, sticky="w", padx=5, pady=5)
        ttk.Combobox(
            formulario,
            textvariable=self.variables["estado"],
            values=ESTADOS_PANTALLA,
            state="readonly",
            width=26,
        ).grid(row=3, column=1, sticky="ew", padx=5, pady=5)

        botones = ttk.Frame(contenedor)
        botones.pack(fill="x", pady=10)
        acciones = (
            ("Programar", self.programar),
            ("Buscar", self.buscar),
            ("Listar", self.listar),
            ("Iniciar", self.iniciar),
            ("Finalizar", self.finalizar),
            ("Cancelar", self.cancelar),
            ("Limpiar", self.limpiar),
        )
        for texto, comando in acciones:
            ttk.Button(botones, text=texto, width=15, command=comando).pack(side="left", padx=3)

    def _crear_tabla(self) -> None:
        marco = ttk.Frame(self, padding=(14, 0, 14, 14))
        marco.pack(fill="both", expand=True)
        columnas = ("codigo", "equipo", "programada", "servicio", "responsable", "costo", "estado", "realizada")
        encabezados = ("Codigo", "Equipo", "Fecha prog.", "Servicio", "Responsable", "Costo", "Estado", "Fecha real.")
        self.tabla = crear_tabla(marco, columnas, encabezados)
        self.tabla.bind("<<TreeviewSelect>>", self.cargar_seleccion)

    def programar(self) -> None:
        try:
            mantenimiento = preventivo.programar_mantenimiento(
                self.variables["codigo_equipo"].get(),
                fecha_a_iso(self.variables["fecha_programada"].get()),
                self.variables["tipo_servicio"].get(),
                self.variables["descripcion"].get(),
                self.variables["responsable"].get(),
                validar_float(self.variables["costo"].get() or 0, "costo"),
            )
            mostrar_info(f"Mantenimiento {mantenimiento['codigo_mantenimiento']} programado.")
            self._cargar_mantenimiento(mantenimiento)
            self.listar()
        except (ValueError, OSError) as error:
            mostrar_error(error)

    def buscar(self) -> None:
        try:
            mantenimiento = preventivo.buscar_mantenimiento(self.variables["codigo_mantenimiento"].get())
            if mantenimiento is None:
                mostrar_error("No existe un mantenimiento con ese codigo.")
                return
            self._cargar_mantenimiento(mantenimiento)
        except (ValueError, OSError) as error:
            mostrar_error(error)

    def listar(self) -> None:
        try:
            limpiar_treeview(self.tabla)
            estado = _estado_modulo(self.variables["estado"].get())
            codigo_equipo = self.variables["codigo_equipo"].get().strip() or None
            if estado == "":
                estado = None
            for mantenimiento in preventivo.listar_mantenimientos(codigo_equipo, estado):
                self.tabla.insert("", "end", values=self._valores_tabla(mantenimiento))
        except (ValueError, OSError) as error:
            mostrar_error(error)

    def iniciar(self) -> None:
        try:
            mantenimiento = preventivo.iniciar_mantenimiento(self.variables["codigo_mantenimiento"].get())
            mostrar_info("Mantenimiento iniciado correctamente.")
            self._cargar_mantenimiento(mantenimiento)
            self.listar()
        except (ValueError, OSError) as error:
            mostrar_error(error)

    def finalizar(self) -> None:
        try:
            mantenimiento = preventivo.finalizar_mantenimiento(
                self.variables["codigo_mantenimiento"].get(),
                fecha_a_iso(self.variables["fecha_realizada"].get(), obligatorio=False),
                self.variables["observaciones"].get(),
                validar_float(self.variables["costo"].get() or 0, "costo"),
            )
            mostrar_info("Mantenimiento finalizado correctamente.")
            self._cargar_mantenimiento(mantenimiento)
            self.listar()
        except (ValueError, OSError) as error:
            mostrar_error(error)

    def cancelar(self) -> None:
        try:
            if not confirmar("Desea cancelar este mantenimiento?"):
                return
            mantenimiento = preventivo.cancelar_mantenimiento(
                self.variables["codigo_mantenimiento"].get(),
                self.variables["observaciones"].get(),
            )
            mostrar_info("Mantenimiento cancelado correctamente.")
            self._cargar_mantenimiento(mantenimiento)
            self.listar()
        except (ValueError, OSError) as error:
            mostrar_error(error)

    def limpiar(self) -> None:
        for variable in self.variables.values():
            variable.set("")
        self.variables["costo"].set("0")

    def cargar_seleccion(self, _evento=None) -> None:
        seleccionado = self.tabla.selection()
        if not seleccionado:
            return
        codigo = self.tabla.item(seleccionado[0], "values")[0]
        mantenimiento = preventivo.buscar_mantenimiento(codigo)
        if mantenimiento:
            self._cargar_mantenimiento(mantenimiento)

    def _valores_tabla(self, mantenimiento: dict) -> tuple:
        return (
            mantenimiento.get("codigo_mantenimiento", ""),
            mantenimiento.get("codigo_equipo", ""),
            fecha_a_pantalla(mantenimiento.get("fecha_programada")),
            mantenimiento.get("tipo_servicio", ""),
            mantenimiento.get("responsable", ""),
            mantenimiento.get("costo", 0),
            _estado_pantalla(mantenimiento.get("estado")),
            fecha_a_pantalla(mantenimiento.get("fecha_realizada")),
        )

    def _cargar_mantenimiento(self, mantenimiento: dict) -> None:
        self.variables["codigo_mantenimiento"].set(mantenimiento.get("codigo_mantenimiento", ""))
        self.variables["codigo_equipo"].set(mantenimiento.get("codigo_equipo", ""))
        self.variables["fecha_programada"].set(fecha_a_pantalla(mantenimiento.get("fecha_programada")))
        self.variables["tipo_servicio"].set(mantenimiento.get("tipo_servicio", ""))
        self.variables["descripcion"].set(mantenimiento.get("descripcion", ""))
        self.variables["responsable"].set(mantenimiento.get("responsable", ""))
        self.variables["costo"].set(str(mantenimiento.get("costo", 0)))
        self.variables["estado"].set(_estado_pantalla(mantenimiento.get("estado")))
        self.variables["fecha_realizada"].set(fecha_a_pantalla(mantenimiento.get("fecha_realizada")))
        self.variables["observaciones"].set(mantenimiento.get("observaciones", ""))
