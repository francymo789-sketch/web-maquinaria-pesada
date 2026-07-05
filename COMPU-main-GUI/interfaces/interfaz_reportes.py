"""Interfaz grafica para reportes del sistema."""

from __future__ import annotations

from datetime import datetime
import tkinter as tk
from tkinter import filedialog, ttk

import reportes
from interfaces.utilidades_interfaz import centrar_ventana, crear_tabla, limpiar_treeview, mostrar_error, mostrar_info


def abrir_interfaz_reportes(maestro) -> tk.Toplevel:
    return VentanaReportes(maestro)


class VentanaReportes(tk.Toplevel):
    def __init__(self, maestro) -> None:
        super().__init__(maestro)
        self.title("Reportes")
        centrar_ventana(self, 1050, 650)
        self.reporte_actual: dict = {}
        self._crear_contenido()
        self.actualizar()

    def _crear_contenido(self) -> None:
        contenedor = ttk.Frame(self, padding=14)
        contenedor.pack(fill="both", expand=True)
        ttk.Label(contenedor, text="Reporte general", style="Titulo.TLabel").pack(anchor="w")

        botones = ttk.Frame(contenedor)
        botones.pack(fill="x", pady=10)
        ttk.Button(botones, text="Actualizar reporte", command=self.actualizar, width=20).pack(side="left", padx=4)
        ttk.Button(botones, text="Exportar reporte", command=self.exportar, width=20).pack(side="left", padx=4)

        self.marco_tarjetas = ttk.Frame(contenedor)
        self.marco_tarjetas.pack(fill="x", pady=(0, 12))

        tablas = ttk.Notebook(contenedor)
        tablas.pack(fill="both", expand=True)
        marco_resumen = ttk.Frame(tablas, padding=8)
        marco_stock = ttk.Frame(tablas, padding=8)
        tablas.add(marco_resumen, text="Resumen")
        tablas.add(marco_stock, text="Stock bajo")
        self.tabla_resumen = crear_tabla(marco_resumen, ("indicador", "valor"), ("Indicador", "Valor"))
        self.tabla_stock = crear_tabla(marco_stock, ("codigo", "nombre", "cantidad", "minimo"), ("Codigo", "Nombre", "Cantidad", "Minimo"))

    def actualizar(self) -> None:
        try:
            equipos = reportes.cargar_maquinaria()
            preventivos = reportes.cargar_mantenimientos()
            correctivos = reportes.cargar_correctivos()
            stock = reportes.cargar_stock()
            reporte = reportes.generar_reporte_general(equipos, preventivos, correctivos, stock)
            costos_correctivos = sum(reportes.obtener_numero(item, ("costo", "costo_total", "valor")) for item in correctivos)
            reporte["costo_total_correctivos"] = costos_correctivos
            reporte["costo_total_mantenimiento"] = costos_correctivos + reporte.get("costo_total_preventivos", 0)
            self.reporte_actual = reporte
            self._pintar_tarjetas()
            self._pintar_tablas(stock)
        except (ValueError, OSError) as error:
            mostrar_error(error)

    def _pintar_tarjetas(self) -> None:
        for hijo in self.marco_tarjetas.winfo_children():
            hijo.destroy()
        datos = self._indicadores()
        for indice, (titulo, valor) in enumerate(datos[:8]):
            tarjeta = ttk.Frame(self.marco_tarjetas, style="Tarjeta.TFrame", padding=10)
            tarjeta.grid(row=indice // 4, column=indice % 4, sticky="ew", padx=5, pady=5)
            ttk.Label(tarjeta, text=titulo, style="Tarjeta.TLabel").pack(anchor="w")
            ttk.Label(tarjeta, text=str(valor), style="Valor.TLabel").pack(anchor="w")
        for columna in range(4):
            self.marco_tarjetas.columnconfigure(columna, weight=1)

    def _pintar_tablas(self, lista_stock: list[dict]) -> None:
        limpiar_treeview(self.tabla_resumen)
        for indicador, valor in self._indicadores():
            self.tabla_resumen.insert("", "end", values=(indicador, valor))

        limpiar_treeview(self.tabla_stock)
        for repuesto in lista_stock:
            cantidad = reportes.obtener_numero(repuesto, ("cantidad", "stock"))
            minimo = reportes.obtener_numero(repuesto, ("stock_minimo", "minimo"))
            if cantidad <= minimo:
                self.tabla_stock.insert(
                    "",
                    "end",
                    values=(repuesto.get("codigo_repuesto", ""), repuesto.get("nombre", ""), int(cantidad), int(minimo)),
                )

    def _indicadores(self) -> list[tuple[str, object]]:
        equipos_estado = self.reporte_actual.get("equipos_por_estado", {})
        preventivos_estado = self.reporte_actual.get("preventivos_por_estado", {})
        correctivos_estado = self.reporte_actual.get("correctivos_por_estado", {})
        correctivos_abiertos = sum(
            correctivos_estado.get(estado, 0)
            for estado in ("Reportado", "En revisión", "En reparación", "En reparaciÃ³n")
        )
        return [
            ("Total de equipos", self.reporte_actual.get("total_equipos", 0)),
            ("Equipos operativos", equipos_estado.get("Operativo", 0)),
            ("Equipos en mantenimiento", equipos_estado.get("En mantenimiento", 0)),
            ("Equipos fuera de servicio", equipos_estado.get("Fuera de servicio", 0)),
            ("Preventivos programados", preventivos_estado.get("Programado", 0)),
            ("Preventivos finalizados", preventivos_estado.get("Completado", 0)),
            ("Correctivos abiertos", correctivos_abiertos),
            ("Correctivos criticos abiertos", self.reporte_actual.get("correctivos_prioridad_critica", 0)),
            ("Repuestos con stock bajo", self.reporte_actual.get("repuestos_bajo_stock", 0)),
            ("Valor total inventario", f"{self.reporte_actual.get('valor_total_stock', 0):.2f}"),
            ("Costos preventivos", f"{self.reporte_actual.get('costo_total_preventivos', 0):.2f}"),
            ("Costos correctivos", f"{self.reporte_actual.get('costo_total_correctivos', 0):.2f}"),
            ("Costo total mantenimiento", f"{self.reporte_actual.get('costo_total_mantenimiento', 0):.2f}"),
        ]

    def exportar(self) -> None:
        if not self.reporte_actual:
            mostrar_error("Primero actualice el reporte.")
            return
        ruta = filedialog.asksaveasfilename(
            title="Exportar reporte",
            defaultextension=".txt",
            filetypes=(("Archivo TXT", "*.txt"), ("Archivo CSV", "*.csv")),
            initialfile=f"reporte_maquinaria_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
        )
        if not ruta:
            return
        try:
            with open(ruta, "w", encoding="utf-8") as archivo:
                archivo.write("REPORTE GENERAL DE MAQUINARIA\n")
                archivo.write(f"Generado: {datetime.now().strftime('%d/%m/%Y %H:%M')}\n\n")
                for indicador, valor in self._indicadores():
                    archivo.write(f"{indicador};{valor}\n")
            mostrar_info("Reporte exportado correctamente.")
        except OSError as error:
            mostrar_error(error)
