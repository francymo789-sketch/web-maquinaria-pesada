"""Interfaz grafica para inventario de repuestos."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

import stock
from interfaces.utilidades_interfaz import (
    centrar_ventana,
    confirmar,
    crear_tabla,
    limpiar_treeview,
    mostrar_error,
    mostrar_info,
    validar_entero,
    validar_float,
)


def abrir_interfaz_stock(maestro) -> tk.Toplevel:
    return VentanaStock(maestro)


class VentanaStock(tk.Toplevel):
    def __init__(self, maestro) -> None:
        super().__init__(maestro)
        self.title("Inventario de repuestos")
        centrar_ventana(self, 1040, 650)
        self.variables = {
            "codigo": tk.StringVar(),
            "nombre": tk.StringVar(),
            "descripcion": tk.StringVar(),
            "cantidad": tk.StringVar(value="0"),
            "stock_minimo": tk.StringVar(value="0"),
            "precio": tk.StringVar(value="0"),
            "movimiento": tk.StringVar(value="0"),
        }
        self._crear_formulario()
        self._crear_tabla()
        self.listar()

    def _crear_formulario(self) -> None:
        contenedor = ttk.Frame(self, padding=14)
        contenedor.pack(fill="x")
        formulario = ttk.LabelFrame(contenedor, text="Datos del repuesto", padding=12)
        formulario.pack(fill="x")
        campos = (
            ("Codigo", "codigo"),
            ("Nombre", "nombre"),
            ("Descripcion", "descripcion"),
            ("Cantidad actual", "cantidad"),
            ("Stock minimo", "stock_minimo"),
            ("Precio unitario", "precio"),
            ("Movimiento", "movimiento"),
        )
        for indice, (etiqueta, clave) in enumerate(campos):
            fila = indice // 4
            columna = (indice % 4) * 2
            ttk.Label(formulario, text=etiqueta).grid(row=fila, column=columna, sticky="w", padx=5, pady=5)
            ttk.Entry(formulario, textvariable=self.variables[clave], width=22).grid(
                row=fila, column=columna + 1, sticky="ew", padx=5, pady=5
            )

        botones = ttk.Frame(contenedor)
        botones.pack(fill="x", pady=10)
        acciones = (
            ("Registrar", self.registrar),
            ("Buscar", self.buscar),
            ("Actualizar", self.actualizar),
            ("Entrada", self.entrada),
            ("Salida", self.salida),
            ("Listar", self.listar),
            ("Stock bajo", self.stock_bajo),
            ("Limpiar", self.limpiar),
        )
        for texto, comando in acciones:
            ttk.Button(botones, text=texto, width=13, command=comando).pack(side="left", padx=3)

    def _crear_tabla(self) -> None:
        marco = ttk.Frame(self, padding=(14, 0, 14, 14))
        marco.pack(fill="both", expand=True)
        columnas = ("codigo", "nombre", "cantidad", "minimo", "precio", "valor", "situacion")
        encabezados = ("Codigo", "Nombre", "Cantidad", "Stock minimo", "Precio unit.", "Valor total", "Situacion")
        self.tabla = crear_tabla(marco, columnas, encabezados)
        self.tabla.tag_configure("bajo", background="#fee2e2")
        self.tabla.bind("<<TreeviewSelect>>", self.cargar_seleccion)

    def registrar(self) -> None:
        try:
            lista = stock.cargar_stock()
            exito, mensaje = stock.registrar_repuesto(
                lista,
                self.variables["codigo"].get(),
                self.variables["nombre"].get(),
                "Otro",
                "General",
                self.variables["descripcion"].get() or "General",
                validar_entero(self.variables["cantidad"].get(), "cantidad"),
                validar_entero(self.variables["stock_minimo"].get(), "stock minimo"),
                validar_float(self.variables["precio"].get(), "precio unitario"),
                "No especificado",
            )
            if not exito:
                mostrar_error(mensaje)
                return
            self._guardar_descripcion(self.variables["codigo"].get())
            mostrar_info(mensaje)
            self.listar()
        except (ValueError, OSError) as error:
            mostrar_error(error)

    def buscar(self) -> None:
        repuesto = stock.buscar_repuesto_por_codigo(stock.cargar_stock(), self.variables["codigo"].get())
        if repuesto is None:
            mostrar_error("No existe un repuesto con ese codigo.")
            return
        self._cargar_repuesto(repuesto)

    def actualizar(self) -> None:
        try:
            lista = stock.cargar_stock()
            repuesto = stock.buscar_repuesto_por_codigo(lista, self.variables["codigo"].get())
            if repuesto is None:
                mostrar_error("No existe un repuesto con ese codigo.")
                return
            repuesto["nombre"] = self.variables["nombre"].get().strip()
            repuesto["descripcion"] = self.variables["descripcion"].get().strip()
            repuesto["modelo_compatible"] = repuesto["descripcion"] or "General"
            repuesto["cantidad"] = validar_entero(self.variables["cantidad"].get(), "cantidad")
            repuesto["stock_minimo"] = validar_entero(self.variables["stock_minimo"].get(), "stock minimo")
            repuesto["precio_unitario"] = validar_float(self.variables["precio"].get(), "precio unitario")
            stock.guardar_stock(lista)
            mostrar_info("Repuesto actualizado correctamente.")
            self.listar()
        except (ValueError, OSError) as error:
            mostrar_error(error)

    def entrada(self) -> None:
        try:
            self._movimiento(abs(validar_entero(self.variables["movimiento"].get(), "movimiento")), "entrada")
        except ValueError as error:
            mostrar_error(error)

    def salida(self) -> None:
        try:
            self._movimiento(-abs(validar_entero(self.variables["movimiento"].get(), "movimiento")), "salida")
        except ValueError as error:
            mostrar_error(error)

    def _movimiento(self, cantidad: int, tipo: str) -> None:
        try:
            if cantidad == 0:
                raise ValueError("La cantidad del movimiento debe ser mayor que cero.")
            if not confirmar(f"Desea registrar esta {tipo} de stock?"):
                return
            lista = stock.cargar_stock()
            exito, mensaje = stock.actualizar_stock(lista, self.variables["codigo"].get(), cantidad)
            if not exito:
                mostrar_error(mensaje)
                return
            mostrar_info(mensaje)
            self.listar()
            self.buscar()
        except (ValueError, OSError) as error:
            mostrar_error(error)

    def listar(self) -> None:
        try:
            limpiar_treeview(self.tabla)
            for repuesto in stock.cargar_stock():
                self._insertar_repuesto(repuesto)
        except (ValueError, OSError) as error:
            mostrar_error(error)

    def stock_bajo(self) -> None:
        try:
            limpiar_treeview(self.tabla)
            for repuesto in stock.listar_repuestos_bajo_stock(stock.cargar_stock()):
                self._insertar_repuesto(repuesto)
        except (ValueError, OSError) as error:
            mostrar_error(error)

    def limpiar(self) -> None:
        for variable in self.variables.values():
            variable.set("")
        self.variables["cantidad"].set("0")
        self.variables["stock_minimo"].set("0")
        self.variables["precio"].set("0")
        self.variables["movimiento"].set("0")

    def cargar_seleccion(self, _evento=None) -> None:
        seleccionado = self.tabla.selection()
        if not seleccionado:
            return
        codigo = self.tabla.item(seleccionado[0], "values")[0]
        repuesto = stock.buscar_repuesto_por_codigo(stock.cargar_stock(), codigo)
        if repuesto:
            self._cargar_repuesto(repuesto)

    def _guardar_descripcion(self, codigo: str) -> None:
        lista = stock.cargar_stock()
        repuesto = stock.buscar_repuesto_por_codigo(lista, codigo)
        if repuesto:
            repuesto["descripcion"] = self.variables["descripcion"].get().strip()
            stock.guardar_stock(lista)

    def _insertar_repuesto(self, repuesto: dict) -> None:
        cantidad = int(repuesto.get("cantidad", 0))
        minimo = int(repuesto.get("stock_minimo", 0))
        precio = float(repuesto.get("precio_unitario", 0))
        bajo = cantidad <= minimo
        self.tabla.insert(
            "",
            "end",
            values=(
                repuesto.get("codigo_repuesto", ""),
                repuesto.get("nombre", ""),
                cantidad,
                minimo,
                f"{precio:.2f}",
                f"{cantidad * precio:.2f}",
                "Stock bajo" if bajo else "Disponible",
            ),
            tags=("bajo",) if bajo else (),
        )

    def _cargar_repuesto(self, repuesto: dict) -> None:
        self.variables["codigo"].set(repuesto.get("codigo_repuesto", ""))
        self.variables["nombre"].set(repuesto.get("nombre", ""))
        self.variables["descripcion"].set(repuesto.get("descripcion", repuesto.get("modelo_compatible", "")))
        self.variables["cantidad"].set(str(repuesto.get("cantidad", 0)))
        self.variables["stock_minimo"].set(str(repuesto.get("stock_minimo", 0)))
        self.variables["precio"].set(str(repuesto.get("precio_unitario", 0)))
