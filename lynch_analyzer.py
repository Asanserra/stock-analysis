#!/usr/bin/env python3
"""
Lynch Stock Analyzer - Implementa la metodología de Peter Lynch + IA + viabilidad operativa
Versión: 1.0
Dependencias: yfinance, pandas, requests
"""

import os
import sys
import json
import argparse
from datetime import datetime
from typing import Dict, List, Tuple, Optional
import warnings

warnings.filterwarnings('ignore')

try:
    import yfinance as yf
    import pandas as pd
except ImportError:
    print("❌ Dependencias faltantes. Instala con:")
    print("   pip install yfinance pandas requests")
    sys.exit(1)


class LynchAnalyzer:
    """Analizador de inversiones según Peter Lynch + IA"""

    # Brokers suizos y disponibilidad
    NEON_CATALOG = 240  # Aproximadamente
    BROKERS_INFO = {
        "neon": {"comisión": 0.005, "divisas": ["CHF"], "acciones": 240},
        "swissquote": {"comisión": 0.001, "divisas": ["CHF", "EUR", "USD"], "acciones": 500},
        "finanzen_zero": {"comisión": 0.001, "divisas": ["EUR"], "acciones": 6000}
    }

    def __init__(self, ticker: str, broker: str = "neon"):
        self.ticker = ticker.upper()
        self.broker = broker.lower()
        self.data = {}
        self.analysis = {}
        self.report = {}

    def fetch_data(self) -> bool:
        """Descarga datos de Yahoo Finance"""
        try:
            stock = yf.Ticker(self.ticker)

            # Información general
            self.data['info'] = stock.info
            self.data['history'] = stock.history(period="5y")

            # Métricas clave
            self.data['pe'] = self.data['info'].get('trailingPE', None)
            self.data['forward_pe'] = self.data['info'].get('forwardPE', None)
            self.data['eps_growth'] = self.data['info'].get('epsTrailingTwelveMonths', None)
            self.data['eps_forward'] = self.data['info'].get('epsCurrentYear', None)
            self.data['price'] = self.data['info'].get('currentPrice', None)
            self.data['market_cap'] = self.data['info'].get('marketCap', None)
            self.data['dividend_yield'] = self.data['info'].get('dividendYield', 0)
            self.data['debt_to_equity'] = self.data['info'].get('debtToEquity', None)
            self.data['cash_per_share'] = self.data['info'].get('bookValue', None)
            self.data['52_week_high'] = self.data['info'].get('fiftyTwoWeekHigh', None)
            self.data['52_week_low'] = self.data['info'].get('fiftyTwoWeekLow', None)
            self.data['revenue'] = self.data['info'].get('totalRevenue', None)
            self.data['revenue_per_share'] = self.data['info'].get('revenuePerShare', None)

            print(f"✅ Datos obtenidos para {self.ticker}")
            return True

        except Exception as e:
            print(f"❌ Error al descargar datos: {e}")
            return False

    def calculate_growth_rate(self) -> Optional[float]:
        """Estima el crecimiento esperado (EPS Growth Rate)"""
        try:
            # Usar forward EPS growth si está disponible
            info = self.data['info']

            # Intentar obtener del histórico de estimaciones
            growth = info.get('earningsGrowth', None)
            if growth:
                return float(growth) * 100

            # Fallback: calcular desde histórico de precios
            if len(self.data['history']) > 0:
                hist = self.data['history']['Close']
                yoy_growth = hist.pct_change(252).mean() * 100  # 252 trading days
                return max(yoy_growth, 5)  # Mínimo 5%

            return 10  # Default conservador

        except Exception as e:
            print(f"⚠️ No se pudo calcular growth rate: {e}")
            return 10

    def calculate_peg(self) -> Dict[str, any]:
        """Calcula PEG y PEGY ratios"""
        result = {"peg": None, "pegy": None, "valuation": None}

        try:
            pe = self.data['pe'] or self.data['forward_pe']
            growth = self.calculate_growth_rate()
            dividend_yield = self.data['dividend_yield'] or 0

            if not pe or not growth or growth <= 0:
                return result

            # PEG = P/E / Growth
            peg = pe / growth if growth > 0 else None
            result['peg'] = round(peg, 2) if peg else None

            # PEGY = P/E / (Growth + Dividend Yield)
            pegy = pe / (growth + (dividend_yield * 100)) if (growth + dividend_yield * 100) > 0 else None
            result['pegy'] = round(pegy, 2) if pegy else None

            # Valoración
            if peg:
                if peg < 0.5:
                    result['valuation'] = "🟢 MUY INFRAVALORADA (Oportunidad de oro)"
                elif peg < 1.0:
                    result['valuation'] = "🟢 INFRAVALORADA"
                elif peg < 1.5:
                    result['valuation'] = "🟡 JUSTA"
                elif peg < 2.0:
                    result['valuation'] = "🟠 LIGERAMENTE SOBREVALORADA"
                else:
                    result['valuation'] = "🔴 SOBREVALORADA"

            return result

        except Exception as e:
            print(f"⚠️ Error calculando PEG: {e}")
            return result

    def categorize_stock(self) -> str:
        """Categoriza la acción según Lynch"""
        growth = self.calculate_growth_rate()

        if growth >= 20:
            return "Fast-Grower (Crecimiento Rápido: 20%+)"
        elif growth >= 10:
            return "Stalwart (Firma Sólida: 10-12%)"
        elif growth >= 5:
            return "Slow Grower (Crecimiento Lento: 5-10%)"
        else:
            return "Cyclical/Turnaround (Cíclica o Recuperación: <5%)"

    def analyze_qualitative(self) -> Dict[str, any]:
        """Analiza los 13 ingredientes de Lynch"""
        analysis = {
            "business_simplicity": self._check_simplicity(),
            "competitive_advantage": self._check_moat(),
            "recurring_revenue": self._check_recurring(),
            "insider_activity": self._check_insiders(),
            "share_buyback": self._check_buybacks(),
            "financial_health": self._check_financial_health(),
            "institutional_ownership": self._check_institutional(),
            "analyst_coverage": self._check_analyst_coverage(),
            "debt_level": self._analyze_debt(),
            "inventory_risk": self._check_inventory_risk(),
            "customer_concentration": "⚠️ Requiere análisis manual de 10-K",
            "pricing_power": "⚠️ Requiere análisis manual",
            "cash_flow": self._check_cash_flow()
        }
        return analysis

    def _check_simplicity(self) -> str:
        """¿Es un negocio "aburrido" pero sólido?"""
        sector = self.data['info'].get('sector', '')
        industry = self.data['info'].get('industry', '')

        boring_keywords = ['waste', 'funeral', 'plumbing', 'pest', 'laundry',
                          'cleaning', 'repair', 'utility', 'infrastructure']

        combined = f"{sector} {industry}".lower()
        if any(keyword in combined for keyword in boring_keywords):
            return "✅ Negocio aburrido pero recurrente"
        return "⚠️ Necesita validación manual"

    def _check_moat(self) -> str:
        """¿Tiene ventaja competitiva (Moat)?"""
        moat_keywords = ['patent', 'trademark', 'proprietary', 'brand',
                        'network effect', 'switching cost', 'scale']

        info_text = str(self.data['info'].get('longBusinessSummary', '')).lower()

        if any(keyword in info_text for keyword in moat_keywords):
            return "✅ Potencial Moat detectado"
        return "⚠️ Requiere análisis de SEC filings"

    def _check_recurring(self) -> str:
        """¿Ingresos recurrentes?"""
        revenue_model = self.data['info'].get('businessSummary', '')
        recurring_keywords = ['subscription', 'recurring', 'software', 'saas',
                             'maintenance', 'supply', 'consumables']

        if any(keyword in revenue_model.lower() for keyword in recurring_keywords):
            return "✅ Modelo recurrente probable"
        return "⚠️ Validar en 10-K"

    def _check_insiders(self) -> str:
        return "⚠️ Requiere acceso a SEC Form 4"

    def _check_buybacks(self) -> str:
        return "⚠️ Requiere análisis de 10-K"

    def _check_financial_health(self) -> str:
        """Salud financiera básica"""
        debt = self.data['debt_to_equity']
        if debt is None:
            return "⚠️ Datos no disponibles"

        if debt < 0.5:
            return "✅ Baja deuda (D/E < 0.5)"
        elif debt < 1.0:
            return "🟡 Deuda moderada"
        else:
            return "🔴 Deuda alta (D/E > 1.0)"

    def _check_institutional(self) -> str:
        return "⚠️ Requiere datos de Bloomberg/FactSet"

    def _check_analyst_coverage(self) -> str:
        target_price = self.data['info'].get('targetMeanPrice', None)
        number_of_analysts = self.data['info'].get('numberOfAnalysts', None)

        if number_of_analysts and number_of_analysts < 5:
            return "✅ Baja cobertura (Oportunidad para busca privada)"
        return f"⚠️ {number_of_analysts} analistas (requiere validación)"

    def _analyze_debt(self) -> str:
        """Analiza la deuda exigible"""
        debt = self.data['debt_to_equity']
        if debt is None:
            return "⚠️ Datos no disponibles"

        if debt < 0.5:
            return "✅ Deuda baja - Segura"
        elif debt < 1.0:
            return "🟡 Deuda moderada"
        else:
            return "🔴 RIESGO: Deuda alta"

    def _check_inventory_risk(self) -> str:
        return "⚠️ Requiere análisis de balance sheet (inventario vs ventas)"

    def _check_cash_flow(self) -> str:
        return "⚠️ Requiere análisis de cash flow statement"

    def check_ai_tailwinds(self) -> Dict[str, any]:
        """Evalúa beneficios de IA según el reporte"""
        return {
            "cost_savings_potential": self._evaluate_cost_savings(),
            "infrastructure_role": self._evaluate_infrastructure(),
            "vertical_integration": self._evaluate_vertical(),
            "ai_exposure": self._evaluate_ai_exposure()
        }

    def _evaluate_cost_savings(self) -> str:
        """¿Puede ahorrar costes con IA?"""
        high_labor_sectors = ['banking', 'insurance', 'logistics', 'customer service',
                            'manufacturing', 'retail']

        sector = self.data['info'].get('sector', '').lower()
        if any(s in sector for s in high_labor_sectors):
            return "✅ Alto potencial de ahorro de costes con IA"
        return "⚠️ Requiere análisis específico"

    def _evaluate_infrastructure(self) -> str:
        """¿Es infraestructura crítica para IA?"""
        critical_keywords = ['semiconductor', 'chip', 'cooling', 'data center',
                           'power', 'cooling system', 'machinery']

        sector = self.data['info'].get('sector', '').lower()
        industry = self.data['info'].get('industry', '').lower()
        combined = f"{sector} {industry}".lower()

        if any(keyword in combined for keyword in critical_keywords):
            return "✅ Infraestructura crítica para IA"
        return "⚠️ No es infraestructura core"

    def _evaluate_vertical(self) -> str:
        """¿Integración vertical (diseña sus propios chips)?"""
        return "⚠️ Requiere análisis de capex y R&D en filings"

    def _evaluate_ai_exposure(self) -> str:
        summary = self.data['info'].get('longBusinessSummary', '').lower()
        if 'artificial intelligence' in summary or 'machine learning' in summary:
            return "✅ Exposición explícita a IA"
        return "⚠️ Validar en earnings calls"

    def check_broker_availability(self) -> Dict[str, any]:
        """Verifica disponibilidad en brokers suizos"""
        return {
            "neon": self._check_neon_availability(),
            "swissquote": "Probablemente disponible (cobertura amplia)",
            "finanzen_zero": "Probablemente disponible (6000+ acciones)",
            "fx_risk": self._evaluate_fx_risk(),
            "dividend_strategy": self._suggest_dividend_strategy()
        }

    def _check_neon_availability(self) -> str:
        """Neon tiene ~240 acciones principales"""
        market_cap = self.data['market_cap']

        if market_cap is None:
            return "⚠️ Requiere verificación manual en Neon"

        if market_cap > 1e9:  # >$1B
            return "✅ Probablemente en Neon (large-cap)"
        return "⚠️ Verificar catálogo de Neon"

    def _evaluate_fx_risk(self) -> str:
        """Evalúa riesgo de cambio de divisas"""
        currency = self.data['info'].get('currency', 'USD')

        if currency == 'CHF' or currency == 'EUR':
            return "✅ Sin riesgo FX significativo"

        dividend_yield = self.data['dividend_yield'] or 0
        if dividend_yield > 0.02:  # >2%
            return f"🔴 RIESGO: Dividendos en {currency}. Neon cobra 1.5% en cambio."
        return f"🟡 Moneda {currency}: Usar ETFs acumulativos en Neon"

    def _suggest_dividend_strategy(self) -> str:
        """Sugiere estrategia según dividendos"""
        dividend_yield = self.data['dividend_yield'] or 0

        if dividend_yield == 0:
            return "✅ Sin dividendos: Comprar directamente"
        elif dividend_yield < 0.02:
            return "🟡 Dividendo bajo: Considerar directa"
        else:
            return "🔴 Dividendo alto: Buscar versión acumulativa o ETF"

    def generate_report(self) -> Dict:
        """Genera reporte completo"""
        print(f"\n{'='*70}")
        print(f"ANÁLISIS LYNCH: {self.ticker}")
        print(f"{'='*70}\n")

        # Validar que tenemos datos mínimos
        if not self.data.get('price'):
            print("❌ Error: No se obtuvieron datos para esta acción.")
            print(f"   Intenta con el ticker de Yahoo Finance (ej: TSM para TSMC)")
            return {}

        # 1. Datos básicos
        print("📊 DATOS BÁSICOS")
        price = self.data['price']
        print(f"  Precio: ${price:.2f}" if price else "  Precio: N/A")
        print(f"  P/E: {self.data['pe']:.2f}" if self.data['pe'] else "  P/E: N/A")
        print(f"  Market Cap: ${self.data['market_cap']/1e9:.2f}B" if self.data['market_cap'] else "  Market Cap: N/A")
        print(f"  Sector: {self.data['info'].get('sector', 'N/A')}")
        print()

        # 2. Categorización
        category = self.categorize_stock()
        print(f"📋 CATEGORÍA: {category}\n")

        # 3. PEG/PEGY
        peg_data = self.calculate_peg()
        print("💰 VALORACIÓN (PEG/PEGY)")
        print(f"  PEG Ratio: {peg_data['peg']}")
        print(f"  PEGY Ratio: {peg_data['pegy']}")
        print(f"  Veredicto: {peg_data['valuation']}\n")

        # 4. Análisis Cualitativo
        qualitative = self.analyze_qualitative()
        print("✨ ANÁLISIS CUALITATIVO (13 Ingredientes)")
        for key, value in qualitative.items():
            print(f"  • {key.replace('_', ' ').title()}: {value}")
        print()

        # 5. IA Tailwinds
        ai = self.check_ai_tailwinds()
        print("🤖 OPORTUNIDADES DE IA")
        for key, value in ai.items():
            print(f"  • {key.replace('_', ' ').title()}: {value}")
        print()

        # 6. Viabilidad Operativa
        broker_data = self.check_broker_availability()
        print("🏦 VIABILIDAD OPERATIVA (Brokers)")
        for key, value in broker_data.items():
            print(f"  • {key.replace('_', ' ').title()}: {value}")
        print()

        # Resumen final
        self._print_final_verdict(peg_data, category, ai)

        # Guardar reporte JSON
        self.report = {
            "ticker": self.ticker,
            "timestamp": datetime.now().isoformat(),
            "price": self.data['price'],
            "pe": self.data['pe'],
            "category": category,
            "peg": peg_data['peg'],
            "pegy": peg_data['pegy'],
            "valuation": peg_data['valuation'],
            "qualitative": qualitative,
            "ai_analysis": ai,
            "broker_availability": broker_data
        }

        return self.report

    def _print_final_verdict(self, peg_data, category, ai):
        """Imprime veredicto final"""
        print("🎯 VEREDICTO FINAL")

        score = 0
        reasons = []

        # PEG score
        if peg_data['peg'] and peg_data['peg'] < 0.5:
            score += 3
            reasons.append("✅ PEG < 0.5 (Muy infravalorada)")
        elif peg_data['peg'] and peg_data['peg'] < 1.0:
            score += 2
            reasons.append("✅ PEG < 1.0 (Infravalorada)")
        elif peg_data['peg'] and peg_data['peg'] > 2.0:
            score -= 2
            reasons.append("❌ PEG > 2.0 (Sobrevalorada)")

        # Growth score
        growth = self.calculate_growth_rate()
        if growth > 20:
            score += 2
            reasons.append(f"✅ Crecimiento acelerado ({growth:.0f}%)")

        # AI tailwinds
        if "Infraestructura crítica para IA" in str(ai.values()):
            score += 2
            reasons.append("✅ Beneficiada por revolución IA")

        print("  Factores positivos:")
        for reason in reasons:
            print(f"    {reason}")

        if score >= 5:
            print(f"\n  📈 RECOMENDACIÓN: COMPRAR (Score: {score}/10)")
        elif score >= 2:
            print(f"\n  🔍 RECOMENDACIÓN: INVESTIGAR MÁS (Score: {score}/10)")
        else:
            print(f"\n  ⚠️ RECOMENDACIÓN: PASAR (Score: {score}/10)")


def main():
    parser = argparse.ArgumentParser(description="Analizador de inversiones Lynch")
    parser.add_argument("ticker", help="Símbolo de la acción (ej: TSMC)")
    parser.add_argument("--broker", default="neon", help="Broker: neon, swissquote, finanzen_zero")
    parser.add_argument("--json", action="store_true", help="Salida en JSON")

    args = parser.parse_args()

    analyzer = LynchAnalyzer(args.ticker, args.broker)

    if not analyzer.fetch_data():
        sys.exit(1)

    report = analyzer.generate_report()

    if args.json:
        print("\n" + json.dumps(report, indent=2, default=str))

    # Guardar en .tmp del directorio actual
    os.makedirs(".tmp", exist_ok=True)
    output_path = f".tmp/{args.ticker}_analysis.json"
    with open(output_path, 'w') as f:
        json.dump(report, f, indent=2, default=str)
    print(f"\n✅ Reporte guardado en: {output_path}")


if __name__ == "__main__":
    main()
