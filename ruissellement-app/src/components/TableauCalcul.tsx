import type { BassinVersant } from '../types';
import { C_2_10, C_100, N_COEFF } from '../types';
import { calculerBassin, calculerTotaux } from '../calculations';

interface Props {
  bassins: BassinVersant[];
  onChange: (bassins: BassinVersant[]) => void;
}

type ChampsSuperficie = 'toiture' | 'pavage' | 'gravier' | 'boise' | 'pelouse';

export default function TableauCalcul({ bassins, onChange }: Props) {
  const updateBassin = (id: number, field: keyof BassinVersant, value: number) => {
    onChange(bassins.map((b) => (b.id === id ? { ...b, [field]: value } : b)));
  };

  const totaux = calculerTotaux(bassins);
  const surfaces: ChampsSuperficie[] = ['toiture', 'pavage', 'gravier', 'boise', 'pelouse'];
  const surfaceLabels: Record<ChampsSuperficie, string> = {
    toiture: 'Toiture',
    pavage: 'Pavage',
    gravier: 'Gravier',
    boise: 'Boisé',
    pelouse: 'Pelouse',
  };

  return (
    <div className="tableau-calcul card">
      <h2>TABLEAU DE CALCUL</h2>
      <div style={{ overflowX: 'auto' }}>
        <table className="main-table">
          <thead>
            <tr>
              <th rowSpan={3}>N°</th>
              <th rowSpan={3}>Bassin<br />versant</th>
              <th rowSpan={3}>Superficie<br />(m²)</th>
              <th colSpan={5} className="header-group">Superficies par type de surface (m²)</th>
              <th colSpan={2} className="header-group">Coefficient de ruissellement équivalent</th>
              <th rowSpan={3}>Coefficient<br />de rugosité<br />N équiv.</th>
            </tr>
            <tr>
              {surfaces.map((s) => (
                <th key={s}>{surfaceLabels[s]}</th>
              ))}
              <th>C équiv.<br />2-10 ans</th>
              <th>C équiv.<br />100 ans</th>
            </tr>
            <tr className="coeff-row">
              <td className="coeff-label">C 2-10 ans</td>
              {surfaces.map((s) => (
                <td key={s} className="coeff-value">{C_2_10[s]}</td>
              ))}
              <td colSpan={3}></td>
            </tr>
            <tr className="coeff-row">
              <td className="coeff-label">C 100 ans</td>
              {surfaces.map((s) => (
                <td key={s} className="coeff-value">{C_100[s]}</td>
              ))}
              <td colSpan={3}></td>
            </tr>
            <tr className="coeff-row">
              <td className="coeff-label">N</td>
              {surfaces.map((s) => (
                <td key={s} className="coeff-value">{N_COEFF[s]}</td>
              ))}
              <td colSpan={3}></td>
            </tr>
          </thead>
          <tbody>
            {bassins.map((bassin, idx) => {
              const r = calculerBassin(bassin);
              return (
                <tr key={bassin.id}>
                  <td className="center">{idx + 1}</td>
                  <td></td>
                  <td className="result">{r.superficieTotal.toFixed(1)}</td>
                  {surfaces.map((s) => (
                    <td key={s}>
                      <input
                        type="number"
                        min={0}
                        step={0.1}
                        value={bassin[s] || ''}
                        placeholder="0.0"
                        onChange={(e) =>
                          updateBassin(bassin.id, s, parseFloat(e.target.value) || 0)
                        }
                        className="cell-input"
                      />
                    </td>
                  ))}
                  <td className="result">{r.cEquiv2_10.toFixed(2)}</td>
                  <td className="result">{r.cEquiv100.toFixed(2)}</td>
                  <td className="result">{r.nEquiv.toFixed(2)}</td>
                </tr>
              );
            })}
          </tbody>
          <tfoot>
            <tr className="totaux-row">
              <td colSpan={2}><strong>TOT</strong></td>
              <td className="result"><strong>{totaux.superficieTotal.toFixed(1)}</strong></td>
              {surfaces.map((s) => (
                <td key={s} className="result">
                  <strong>
                    {bassins.reduce((sum, b) => sum + (b[s] || 0), 0).toFixed(1)}
                  </strong>
                </td>
              ))}
              <td className="result"><strong>{totaux.cEquiv2_10.toFixed(2)}</strong></td>
              <td className="result"><strong>{totaux.cEquiv100.toFixed(2)}</strong></td>
              <td className="result"><strong>{totaux.nEquiv.toFixed(2)}</strong></td>
            </tr>
          </tfoot>
        </table>
      </div>
    </div>
  );
}
