import type { ProjetData } from '../types';

interface Props {
  projet: ProjetData;
  onChange: (p: ProjetData) => void;
  nombreBassins: number;
  onNombreBassinsChange: (n: number) => void;
}

export default function ProjetForm({ projet, onChange, nombreBassins, onNombreBassinsChange }: Props) {
  const set = (key: keyof ProjetData) => (e: React.ChangeEvent<HTMLInputElement>) =>
    onChange({ ...projet, [key]: e.target.value });

  return (
    <div className="projet-form card">
      <h2>DONNÉES DE PROJET</h2>
      <div className="grid-2col">
        <div className="field-row">
          <label>N° de projet :</label>
          <input value={projet.numero} onChange={set('numero')} placeholder="SLAA-001" />
        </div>
        <div className="field-row">
          <label>Description :</label>
          <input value={projet.description} onChange={set('description')} placeholder="Buckingham Plaza" />
        </div>
        <div className="field-row">
          <label>Client :</label>
          <input value={projet.client} onChange={set('client')} placeholder="SLAA Inc" />
        </div>
        <div className="field-row">
          <label>Station IDF :</label>
          <input value={projet.stationIDF} onChange={set('stationIDF')} placeholder="Aéroport international MacDonald-Cartier, Ottawa" />
        </div>
      </div>
      <div className="field-row mt-1">
        <label><strong>Nombre de bassins versants :</strong></label>
        <input
          type="number"
          min={1}
          max={20}
          value={nombreBassins}
          onChange={(e) => onNombreBassinsChange(Math.max(1, Math.min(20, parseInt(e.target.value) || 1)))}
          style={{ width: 80 }}
        />
      </div>
    </div>
  );
}
