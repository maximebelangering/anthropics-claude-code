import Anthropic from '@anthropic-ai/sdk';
import type { BassinVersant, ProjetData } from './types';
import { TABLEAU_3_4_C, TABLEAU_3_4_N } from './types';
import { calculerBassin, calculerTotaux } from './calculations';

const client = new Anthropic({
  apiKey: import.meta.env.VITE_ANTHROPIC_API_KEY,
  dangerouslyAllowBrowser: true,
});

const SYSTEM_PROMPT = `Tu es un ingénieur civil expert en hydrologie et en gestion des eaux pluviales,
spécialisé dans la méthode rationnelle (Rational Method) selon le Code de conception 2024-11-01.

Tu aides les utilisateurs à remplir et analyser le formulaire "Coefficient de ruissellement équivalent existant".

Contexte technique:
- TABLEAU 3.4 Coefficients de ruissellement C (2 à 10 ans / 51 à 100 ans):
${JSON.stringify(TABLEAU_3_4_C, null, 2)}

- TABLEAU 3.4 Coefficients de rugosité K (Manning):
${JSON.stringify(TABLEAU_3_4_N, null, 2)}

- Coefficients par défaut utilisés dans le formulaire:
  C 2-10 ans: Toiture=0.95, Pavage=0.90, Gravier=0.75, Boisé=0.10, Pelouse=0.15
  C 100 ans: Toiture=0.95, Pavage=0.95, Gravier=0.95, Boisé=0.17, Pelouse=0.25
  N (Manning): Toiture=0.02, Pavage=0.015, Gravier=0.05, Boisé=0.40, Pelouse=0.15

- Formule C équivalent: C_éq = Σ(Ci × Ai) / Σ(Ai)
- Formule N équivalent: N_éq = Σ(Ni × Ai) / Σ(Ai)

Réponds toujours en français. Sois précis, concis et technique.`;

export interface ClaudeMessage {
  role: 'user' | 'assistant';
  content: string;
}

export async function envoyerMessage(
  messages: ClaudeMessage[],
  projet: ProjetData,
  bassins: BassinVersant[],
  onStream: (text: string) => void
): Promise<string> {
  // Contexte dynamique du projet courant
  const contextProjet = `
État actuel du formulaire:
Projet: ${projet.numero} - ${projet.description}
Client: ${projet.client} | Station IDF: ${projet.stationIDF}
Nombre de bassins versants: ${bassins.length}

${bassins.map((b, i) => {
  const r = calculerBassin(b);
  return `Bassin ${i + 1}: Superficie=${r.superficieTotal}m² (Toiture=${b.toiture}, Pavage=${b.pavage}, Gravier=${b.gravier}, Boisé=${b.boise}, Pelouse=${b.pelouse}) → C2-10=${r.cEquiv2_10}, C100=${r.cEquiv100}, N=${r.nEquiv}`;
}).join('\n')}

Totaux: ${JSON.stringify(calculerTotaux(bassins))}
`;

  const messagesAvecContexte: Anthropic.MessageParam[] = messages.map((m) => ({
    role: m.role,
    content: m.content,
  }));

  // Injecter le contexte du projet dans le dernier message utilisateur
  if (messagesAvecContexte.length > 0 && messagesAvecContexte[messagesAvecContexte.length - 1].role === 'user') {
    const lastMsg = messagesAvecContexte[messagesAvecContexte.length - 1];
    lastMsg.content = `[Contexte du formulaire actuel:\n${contextProjet}]\n\n${lastMsg.content}`;
  }

  let fullText = '';

  const stream = client.messages.stream({
    model: 'claude-opus-4-6',
    max_tokens: 2048,
    thinking: { type: 'adaptive' },
    system: SYSTEM_PROMPT,
    messages: messagesAvecContexte,
  });

  for await (const event of stream) {
    if (
      event.type === 'content_block_delta' &&
      event.delta.type === 'text_delta'
    ) {
      fullText += event.delta.text;
      onStream(event.delta.text);
    }
  }

  return fullText;
}
