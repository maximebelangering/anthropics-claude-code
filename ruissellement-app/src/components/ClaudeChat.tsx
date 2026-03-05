import { useState, useRef, useEffect } from 'react';
import type { BassinVersant, ProjetData } from '../types';
import { envoyerMessage, type ClaudeMessage } from '../claudeService';

interface Props {
  projet: ProjetData;
  bassins: BassinVersant[];
}

const SUGGESTIONS = [
  'Analyse mes coefficients de ruissellement',
  'Quelles surfaces devrais-je vérifier ?',
  'Explique la méthode de calcul C équivalent',
  'Mon projet est-il conforme au Code de conception ?',
];

export default function ClaudeChat({ projet, bassins }: Props) {
  const [messages, setMessages] = useState<ClaudeMessage[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [streamingText, setStreamingText] = useState('');
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, streamingText]);

  const envoyer = async (texte?: string) => {
    const msg = texte ?? input.trim();
    if (!msg || loading) return;

    const newMessages: ClaudeMessage[] = [...messages, { role: 'user', content: msg }];
    setMessages(newMessages);
    setInput('');
    setLoading(true);
    setStreamingText('');

    try {
      let accum = '';
      await envoyerMessage(newMessages, projet, bassins, (delta) => {
        accum += delta;
        setStreamingText(accum);
      });

      setMessages([...newMessages, { role: 'assistant', content: accum }]);
    } catch (err) {
      console.error(err);
      setMessages([
        ...newMessages,
        {
          role: 'assistant',
          content: '⚠️ Erreur de connexion à Claude. Vérifiez votre clé API (VITE_ANTHROPIC_API_KEY).',
        },
      ]);
    } finally {
      setLoading(false);
      setStreamingText('');
    }
  };

  return (
    <div className="claude-chat card">
      <div className="chat-header">
        <div className="claude-badge">Claude AI</div>
        <h2>Assistant Hydrologique</h2>
        <p className="chat-subtitle">Posez vos questions sur le formulaire, les coefficients ou les calculs.</p>
      </div>

      {messages.length === 0 && (
        <div className="suggestions">
          {SUGGESTIONS.map((s) => (
            <button key={s} className="suggestion-btn" onClick={() => envoyer(s)}>
              {s}
            </button>
          ))}
        </div>
      )}

      <div className="chat-messages">
        {messages.map((m, i) => (
          <div key={i} className={`message ${m.role}`}>
            <div className="message-label">{m.role === 'user' ? 'Vous' : 'Claude'}</div>
            <div className="message-content" style={{ whiteSpace: 'pre-wrap' }}>
              {m.content}
            </div>
          </div>
        ))}
        {loading && streamingText && (
          <div className="message assistant">
            <div className="message-label">Claude</div>
            <div className="message-content" style={{ whiteSpace: 'pre-wrap' }}>
              {streamingText}
              <span className="cursor">▌</span>
            </div>
          </div>
        )}
        {loading && !streamingText && (
          <div className="message assistant">
            <div className="message-label">Claude</div>
            <div className="thinking">
              <span></span><span></span><span></span>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <div className="chat-input-area">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Posez votre question à Claude..."
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault();
              envoyer();
            }
          }}
          disabled={loading}
          rows={2}
        />
        <button onClick={() => envoyer()} disabled={loading || !input.trim()} className="send-btn">
          {loading ? '...' : 'Envoyer'}
        </button>
      </div>
    </div>
  );
}
