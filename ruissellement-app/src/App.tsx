import { useState, useEffect } from 'react';
import type { BassinVersant, ProjetData } from './types';
import ProjetForm from './components/ProjetForm';
import TableauCalcul from './components/TableauCalcul';
import TableauReference from './components/TableauReference';
import ClaudeChat from './components/ClaudeChat';
import './App.css';

const DEFAULT_PROJET: ProjetData = {
  numero: 'SLAA-001',
  description: 'Buckingham Plaza',
  client: 'SLAA Inc',
  stationIDF: 'Aéroport international MacDonald-Cartier, Ottawa',
};

function creerBassins(n: number): BassinVersant[] {
  return Array.from({ length: n }, (_, i) => ({
    id: i + 1,
    superficie: 0,
    toiture: 0,
    pavage: 0,
    gravier: 0,
    boise: 0,
    pelouse: 0,
  }));
}

export default function App() {
  const [projet, setProjet] = useState<ProjetData>(DEFAULT_PROJET);
  const [nombreBassins, setNombreBassins] = useState(6);
  const [bassins, setBassins] = useState<BassinVersant[]>(() => creerBassins(6));
  const [onglet, setOnglet] = useState<'formulaire' | 'reference' | 'assistant'>('formulaire');

  useEffect(() => {
    setBassins((prev) => {
      if (nombreBassins > prev.length) {
        return [
          ...prev,
          ...Array.from({ length: nombreBassins - prev.length }, (_, i) => ({
            id: prev.length + i + 1,
            superficie: 0,
            toiture: 0,
            pavage: 0,
            gravier: 0,
            boise: 0,
            pelouse: 0,
          })),
        ];
      }
      return prev.slice(0, nombreBassins);
    });
  }, [nombreBassins]);

  return (
    <div className="app">
      <header className="app-header">
        <h1>Coefficient de ruissellement équivalent existant</h1>
        <p className="header-subtitle">Calcul selon le Code de conception 2024-11-01</p>
      </header>

      <nav className="tabs">
        <button
          className={onglet === 'formulaire' ? 'tab active' : 'tab'}
          onClick={() => setOnglet('formulaire')}
        >
          Formulaire de calcul
        </button>
        <button
          className={onglet === 'reference' ? 'tab active' : 'tab'}
          onClick={() => setOnglet('reference')}
        >
          TABLEAU 3.4 — Référence
        </button>
        <button
          className={onglet === 'assistant' ? 'tab active' : 'tab'}
          onClick={() => setOnglet('assistant')}
        >
          Assistant Claude AI
        </button>
      </nav>

      <main className="main-content">
        {onglet === 'formulaire' && (
          <>
            <ProjetForm
              projet={projet}
              onChange={setProjet}
              nombreBassins={nombreBassins}
              onNombreBassinsChange={setNombreBassins}
            />
            <TableauCalcul bassins={bassins} onChange={setBassins} />
          </>
        )}
        {onglet === 'reference' && <TableauReference />}
        {onglet === 'assistant' && <ClaudeChat projet={projet} bassins={bassins} />}
      </main>
    </div>
  );
}
