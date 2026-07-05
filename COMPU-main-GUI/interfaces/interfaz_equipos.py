"""Interfaz grafica para gestion de equipos."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

import equipos
from interfaces.utilidades_interfaz import (
    centrar_ventana,
    crear_tabla,
    limpiar_treeview,
    mostrar_error,
    mostrar_info,
    validar_float,
)


ESTADOS = (
    "Operativo",
    "En mantenimiento preventivo",
    "En mantenimiento correctivo",
    "Fuera de servicio",
)


def abrir_interfaz_equipos(maestro) -> tk.Toplevel:
    return VentanaEquipos(maestro)


class VentanaEquipos(tk.Toplevel):
    def __init__(self, maestro) -> None:
        super().__init__(maestro)
        self.title("Gestion de equipos")
        centrar_ventana(self, 980, 620)
        self.variables = {
            "codigo": tk.StringVar(),
            "nombre": tk.StringVar(),
            "modelo": tk.StringVar(),
            "area": tk.StringVar(),
            "horas": tk.StringVar(),
            "estado": tk.StringVar(value="Operativo"),
        }
        self._crear_formulario()
        self._crear_tabla()
        self.listar()

    def _crear_formulario(self) -> None:
        contenedor = ttk.Frame(self, padding=14)
        contenedor.pack(fill="x")
        formulario = ttk.LabelFrame(contenedor, text="Datos del equipo", padding=12)
        formulario.pack(fill="x")

        campos = (
            ("Codigo", "codigo"),
            ("Nombre o descripcion", "nombre"),
            ("Modelo", "modelo"),
            ("Area asignada", "area"),
            ("Horas de uso", "horas"),
        )
        for indice, (etiqueta, clave) in enumerate(campos):
            fila = indice // 3
            columna = (indice % 3) * 2
            ttk.Label(formulario, text=etiqueta).grid(row=fila, column=columna, sticky="w", padx=5, pady=5)
            ttk.Entry(formulario, textvariable=self.variables[clave], width=26).grid(
                row=fila, column=columna + 1, sticky="ew", padx=5, pady=5
            )

        ttk.Label(formulario, text="Estado").grid(row=1, column=4, sticky="w", padx=5, pady=5)
        ttk.Combobox(
            formulario,
            textvariable=self.variables["estado"],
            values=ESTADOS,
            state="readonly",
            width=24,
        ).grid(row=1, column=5, sticky="ew", padx=5, pady=5)

        botones = ttk.Frame(contenedor)
        botones.pack(fill="x", pady=10)
        acciones = (
            ("Registrar", self.registrar),
            ("Buscar", self.buscar),
            ("Actualizar", self.actualizar),
            ("Listar todos", self.listar),
            ("Limpiar", self.limpiar),
        )
        for texto, comando in acciones:
            ttk.Button(botones, text=texto, width=18, command=comando).pack(side="left", padx=4)

    def _crear_tabla(self) -> None:
        marco = ttk.Frame(self, padding=(14, 0, 14, 14))
        marco.pack(fill="both", expand=True)
        columnas = ("codigo", "nombre", "modelo", "area", "horas", "estado")
        self.tabla = crear_tabla(marco, columnas, ("Codigo", "Nombre", "Modelo", "Area", "Horas", "Estado"))
        self.tabla.bind("<<TreeviewSelect>>", self.cargar_seleccion)

    def _datos_formulario(self) -> dict:
        return {
            "codigo": self.variables["codigo"].get().strip(),
            "nombre": self.variables["nombre"].get().strip(),
            "modelo": self.variables["modelo"].get().strip(),
            "area": self.variables["area"].get().strip(),
            "horas": validar_float(self.variables["horas"].get().strip(), "horas de uso"),
            "estado": self.variables["estado"].get().strip(),
        }

    def registrar(self) -> None:
        try:
            datos = self._datos_formulario()
            equipos.registrar_equipo(
                datos["codigo"],
                datos["nombre"],
                datos["modelo"],
                datos["horas"],
                datos["area"],
                datos["estado"],
            )
            mostrar_info("Equipo registrado correctamente.")
            self.listar()
        except (ValueError, OSError) as error:
            mostrar_error(error)

    def buscar(self) -> None:
        try:
            equipo = equipos.buscar_equipo(self.variables["codigo"].get())
            if equipo is None:
                mostrar_error("No existe un equipo con ese codigo.")
                return
            self._cargar_equipo(equipo)
        except (ValueError, OSError) as error:
            mostrar_error(error)

    def actualizar(self) -> None:
        try:
            datos = self._datos_formulario()
            equipos.actualizar_datos_tecnicos(
                datos["codigo"],
                horas_uso=datos["horas"],
                modelo=datos["modelo"],
                area_asignada=datos["area"],
                estado=datos["estado"],
            )
            mostrar_info("Equipo actualizado correctamente.")
            self.listar()
        except (ValueError, OSError) as error:
            mostrar_error(error)

    def listar(self) -> None:
        try:
            limpiar_treeview(self.tabla)
            for equipo in equipos.listar_equipos():
                self.tabla.insert(
                    "",
                    "end",
                    values=(
                        equipo.get("codigo", ""),
                        equipo.get("nombre", ""),
                        equipo.get("modelo", ""),
                        equipo.get("area_asignada", ""),
                        equipo.get("horas_uso", 0),
                        equipo.get("estado", ""),
                    ),
                )
        except (ValueError, OSError) as error:
            mostrar_error(error)

    def limpiar(self) -> None:
        for variable in self.variables.values():
            variable.set("")
        self.variables["estado"].set("Operativo")

    def cargar_seleccion(self, _evento=None) -> None:
        seleccionado = self.tabla.selection()
        if not seleccionado:
            return
        valores = self.tabla.item(seleccionado[0], "values")
        claves = ("codigo", "nombre", "modelo", "area", "horas", "estado")
        for clave, valor in zip(claves, valores):
            self.variables[clave].set(valor)

    def _cargar_equipo(self, equipo: dict) -> None:
        self.variables["codigo"].set(equipo.get("codigo", ""))
        self.variables["nombre"].set(equipo.get("nombre", ""))
        self.variables["modelo"].set(equipo.get("modelo", ""))
        self.variables["area"].set(equipo.get("area_asignada", ""))
        self.variables["horas"].set(str(equipo.get("horas_uso", "")))
        self.variables["estado"].set(equipo.get("estado", "Operativo"))
