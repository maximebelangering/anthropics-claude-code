import { TABLEAU_3_4_C, TABLEAU_3_4_N } from '../types';

export default function TableauReference() {
  return (
    <div className="tableau-reference card">
      <h2>TABLEAU 3.4 — Code de conception (2024-11-01)</h2>

      {/* Coefficients de ruissellement C */}
      <div className="ref-section">
        <table className="ref-table">
          <thead>
            <tr>
              <th colSpan={4} className="ref-title">Coefficients de ruissellement C</th>
            </tr>
            <tr>
              <th colSpan={2} className="surface-header">Surface d'écoulement</th>
              <th colSpan={2} className="periode-header">Période de retour</th>
            </tr>
            <tr>
              <th>Type</th>
              <th>Caractéristique</th>
              <th>2 à 10 ans</th>
              <th>51 à 100 ans</th>
            </tr>
          </thead>
          <tbody>
            {TABLEAU_3_4_C.map((row, i) => (
              <tr key={i}>
                <td className={row.caracteristique ? '' : 'bold'}>{row.surface}</td>
                <td>{row.caracteristique}</td>
                <td className="center">{row.c2_10.toFixed(2)}</td>
                <td className="center">{row.c100.toFixed(2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Coefficients de rugosité K */}
      <div className="ref-section mt-2">
        <table className="ref-table">
          <thead>
            <tr>
              <th colSpan={3} className="ref-title ref-title-k">Coefficients de rugosité K</th>
            </tr>
            <tr>
              <th colSpan={2}>Surface d'écoulement</th>
              <th>K</th>
            </tr>
          </thead>
          <tbody>
            {TABLEAU_3_4_N.map((row, i) => (
              <tr key={i}>
                <td className="bold">{row.surface}</td>
                <td>{row.caracteristique}</td>
                <td className="center">{row.k.toFixed(3)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
