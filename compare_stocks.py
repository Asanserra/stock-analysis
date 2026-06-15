#!/usr/bin/env python3
"""
Stock Comparison Tool - Analiza múltiples acciones y genera ranking
"""

import sys
import json
import pandas as pd
from lynch_analyzer import LynchAnalyzer

def analyze_multiple(tickers: list) -> pd.DataFrame:
    """Analiza múltiples acciones y retorna un DataFrame comparativo"""

    results = []

    for ticker in tickers:
        print(f"\n🔄 Analizando {ticker}...", end="", flush=True)

        analyzer = LynchAnalyzer(ticker)

        if not analyzer.fetch_data():
            print(f" ❌")
            continue

        peg = analyzer.calculate_peg()
        category = analyzer.categorize_stock()
        growth = analyzer.calculate_growth_rate()
        ai = analyzer.check_ai_tailwinds()

        # Score final
        score = 0
        if peg['peg'] and peg['peg'] < 0.5:
            score += 3
        elif peg['peg'] and peg['peg'] < 1.0:
            score += 2
        elif peg['peg'] and peg['peg'] > 2.0:
            score -= 2

        if growth > 20:
            score += 2

        if "Infraestructura crítica para IA" in str(ai.values()):
            score += 2

        results.append({
            'Ticker': ticker,
            'Precio': analyzer.data['price'],
            'P/E': analyzer.data['pe'],
            'PEG': peg['peg'],
            'Crecimiento %': growth,
            'Categoría': category.split('(')[0].strip(),
            'Deuda (D/E)': analyzer.data['debt_to_equity'],
            'Div Yield %': (analyzer.data['dividend_yield'] or 0) * 100,
            'IA Tailwind': '✅' if "Infraestructura" in str(ai.values()) else '⚠️',
            'Score': score,
            'Veredicto': peg['valuation']
        })

        print(f" ✅")

    df = pd.DataFrame(results)

    # Ordenar por score descendente
    df = df.sort_values('Score', ascending=False)

    return df


def print_table(df: pd.DataFrame):
    """Imprime tabla bonita"""

    print("\n" + "="*150)
    print("COMPARATIVA DE OPORTUNIDADES DE INVERSIÓN (Lynch + IA)")
    print("="*150)
    print()

    # Formatear columnas numéricas
    pd.options.display.float_format = '{:.2f}'.format

    print(df.to_string(index=False))

    print("\n" + "="*150)
    print("LEYENDA DE VEREDICTOS")
    print("="*150)
    print("🟢 MUY INFRAVALORADA (PEG < 0.5)     → COMPRAR FUERTE")
    print("🟢 INFRAVALORADA (PEG 0.5-1.0)       → CONSIDERAR")
    print("🟡 JUSTA (PEG 1.0-1.5)                → NEUTRAL")
    print("🟠 CARA (PEG 1.5-2.0)                 → EVITAR")
    print("🔴 SOBREVALORADA (PEG > 2.0)         → VENDER/PASAR")
    print()
    print("Score: 5+ = COMPRAR | 2-4 = INVESTIGAR | <2 = PASAR")
    print()


def export_json(df: pd.DataFrame, filename: str = ".tmp/comparison.json"):
    """Exporta en JSON"""
    df.to_json(filename, orient='records', indent=2)
    print(f"\n✅ Análisis exportado a: {filename}")


def main():
    # Lista de oportunidades del reporte
    opportunities = [
        # IA Infrastructure
        ("TSM", "TSMC - Semiconductor foundry (Match de Oro Lynch)"),
        ("ASML", "ASML - Maquinaria para chips"),
        ("AMAT", "Applied Materials - Equipo semiconductor"),
        ("LRCX", "Lam Research - Equipo semiconductor"),

        # Cooling/Infrastructure
        ("MOD", "Modine - Refrigeración data centers"),
        ("AMZN", "Amazon - Infraestructura + IA"),

        # Memory
        ("MU", "Micron - Memorias RAM (Crecimientos anómalos)"),

        # Turnarounds
        ("FLR", "Fluor - Recuperación de contratos"),
        ("ACHC", "Acadia Healthcare - Turnaround en salud mental"),

        # Cyclicals
        ("DAL", "Delta Airlines - Cíclica"),
        ("AA", "Alcoa - Material base (cíclico)"),
    ]

    print("\n🔍 ANÁLISIS DE OPORTUNIDADES ESPECIALES (Reporte Lynch + IA)")
    print("=" * 150)
    print()
    print("Oportunidades siendo analizadas:")
    for ticker, desc in opportunities:
        print(f"  • {ticker:6} - {desc}")
    print()

    tickers = [t[0] for t in opportunities]

    # Analizar
    df = analyze_multiple(tickers)

    # Mostrar tabla
    if not df.empty:
        print_table(df)

        # Exportar JSON
        export_json(df)

        # Análisis profundo de top 3
        print("\n" + "="*150)
        print("TOP 3 OPORTUNIDADES - ANÁLISIS DETALLADO")
        print("="*150)

        for idx, row in df.head(3).iterrows():
            print(f"\n#{idx+1} - {row['Ticker']}")
            print("-" * 50)
            print(f"  • Precio: ${row['Precio']:.2f}")
            print(f"  • P/E: {row['P/E']:.2f} | PEG: {row['PEG']:.2f}")
            print(f"  • Crecimiento: {row['Crecimiento %']:.1f}%")
            print(f"  • Categoría: {row['Categoría']}")
            print(f"  • Deuda (D/E): {row['Deuda (D/E)']:.2f}")
            print(f"  • Dividendo: {row['Div Yield %']:.2f}%")
            print(f"  • IA Tailwind: {row['IA Tailwind']}")
            print(f"  • Score Final: {row['Score']}/10")
            print(f"  • Veredicto: {row['Veredicto']}")

    else:
        print("❌ No se obtuvieron datos para analizar")


if __name__ == "__main__":
    main()
