import { useEffect, useMemo, useRef, useState } from 'react';
import { Activity, Bot, Brain, ChevronDown, CircleStop, Cpu, Menu, Mic, Moon, Plus, Send, Settings, ShieldCheck, Sparkles, Volume2, VolumeX, Wifi, X } from 'lucide-react';
import { AkiraAvatar } from './components/AkiraAvatar';
import { checkHealth, fetchFreeModels, streamChat } from './lib/api';
import type { AvatarState, ChatMessage, FreeModel } from './types';

const SYSTEM = `You are AKIRA AI, a calm, intelligent personal assistant created by MD Riyad Ahammed. Understand Bangla, Banglish and English. Help with programming, web development, ethical cybersecurity, research and learning. Be honest about limitations.`;
type Message = { role: 'user' | 'assistant'; content: string };

export default function App() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [models, setModels] = useState<FreeModel[]>([]);
  const [model, setModel] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [avatarState, setAvatarState] = useState<AvatarState>('neutral');
  const [highQuality, setHighQuality] = useState(false);
  const [voiceOn, setVoiceOn] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [apiStatus, setApiStatus] = useState<'checking'|'online'|'offline'>('checking');
  const abortRef = useRef<AbortController | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let alive = true;
    checkHealth().then(() => alive && setApiStatus('online')).catch(() => alive && setApiStatus('offline'));
    fetchFreeModels().then(list => {
      if (!alive) return;
      setModels(list);
      if (list.length) setModel(list[0].id);
      else setError('No free OpenRouter models returned. Check backend configuration and API access.');
    }).catch(e => alive && setError(`${e.message}. Check VITE_API_BASE_URL and backend status.`));
    return () => { alive = false; };
  }, []);

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages, loading]);
  const canSend = useMemo(() => !!input.trim() && !!model && !loading, [input, model, loading]);

  async function sendMessage() {
    const text = input.trim();
    if (!text || !model || loading) return;
    const next: Message[] = [...messages, { role: 'user', content: text }, { role: 'assistant', content: '' }];
    setMessages(next); setInput(''); setLoading(true); setError(''); setAvatarState('thinking');
    const controller = new AbortController(); abortRef.current = controller;
    try {
      const payload: ChatMessage[] = next.slice(0, -1).map(m => ({ role: m.role, content: m.content }));
      await streamChat(payload, model, {
        systemPrompt: SYSTEM, signal: controller.signal,
        onDelta: delta => {
          setAvatarState('speaking');
          setMessages(current => {
            const copy = [...current];
            copy[copy.length - 1] = { role: 'assistant', content: copy[copy.length - 1].content + delta };
            return copy;
          });
        }
      });
      if (voiceOn) {
        const latest = document.querySelector('[data-last-answer="true"]')?.textContent || '';
        if ('speechSynthesis' in window && latest) {
          const utterance = new SpeechSynthesisUtterance(latest);
          utterance.lang = /[\u0980-\u09FF]/.test(latest) ? 'bn-BD' : 'en-US';
          utterance.onend = () => setAvatarState('neutral');
          window.speechSynthesis.speak(utterance);
        }
      }
    } catch (e) {
      if ((e as Error).name !== 'AbortError') setError((e as Error).message || 'Chat request failed.');
      setAvatarState('neutral');
    } finally { setLoading(false); abortRef.current = null; if (!voiceOn) setAvatarState('neutral'); }
  }

  function stop() { abortRef.current?.abort(); window.speechSynthesis?.cancel(); setLoading(false); setAvatarState('neutral'); }
  function speak(text: string) {
    if (!('speechSynthesis' in window)) { setError('Speech synthesis is not supported in this browser.'); return; }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = /[\u0980-\u09FF]/.test(text) ? 'bn-BD' : 'en-US';
    utterance.onstart = () => setAvatarState('speaking');
    utterance.onend = () => setAvatarState('neutral');
    window.speechSynthesis.speak(utterance);
  }

  return <div className="app-shell">
    <aside className={`sidebar ${sidebarOpen ? 'open' : ''}`}>
      <div className="brand"><div className="brand-mark"><Bot size={22}/></div><div><b>AKIRA</b><small>PERSONAL AI SYSTEM</small></div><button className="icon-btn mobile-close" onClick={() => setSidebarOpen(false)}><X size={18}/></button></div>
      <button className="new-chat" onClick={() => { setMessages([]); setError(''); setSidebarOpen(false); }}><Plus size={17}/> New conversation</button>
      <div className="side-label">WORKSPACE</div>
      <div className="nav-item active"><Sparkles size={17}/> AI Conversation <span className="live-dot"/></div>
      <div className="nav-item"><Brain size={17}/> Memory <span className="soon">READY</span></div>
      <div className="nav-item"><Cpu size={17}/> Model Manager</div>
      <div className="nav-item"><ShieldCheck size={17}/> Security Tools</div>
      <div className="side-bottom"><div className="profile"><div className="avatar-mini">R</div><div><b>MD Riyad Ahammed</b><small>Project creator</small></div></div><div className="side-foot">AKIRA AI · BUILD 1.0</div></div>
    </aside>
    {sidebarOpen && <button className="scrim" onClick={() => setSidebarOpen(false)} aria-label="Close navigation"/>}
    <main className="main">
      <header className="topbar"><button className="icon-btn menu-btn" onClick={() => setSidebarOpen(true)}><Menu/></button><div className="crumb">Workspace <span>/</span> <b>AI Conversation</b></div><div className="top-actions"><div className={`connection ${apiStatus}`}><span/> {apiStatus === 'online' ? 'Backend online' : apiStatus === 'offline' ? 'Backend offline' : 'Connecting'}</div><button className="icon-btn" title="Toggle graphics quality" onClick={() => setHighQuality(v => !v)}><Activity size={18}/></button></div></header>
      <section className="content">
        <div className="hero-row"><div><div className="eyebrow"><span className="pulse"/> YOUR PERSONAL AI COMPANION</div><h1>Meet <span>AKIRA.</span></h1><p className="subtitle">Think clearly. Build boldly. Explore beyond.</p></div><div className="model-select"><label>AI MODEL</label><div className="select-wrap"><select value={model} onChange={e => setModel(e.target.value)}><option value="">No free model available</option>{models.map(m => <option key={m.id} value={m.id}>{m.name}</option>)}</select><ChevronDown size={15}/></div><small>{models.length} free models detected</small></div></div>
        <div className="stage">
          <div className="stage-grid"/>
          <div className="stage-info"><span className="status-pill"><i/> {avatarState.toUpperCase()}</span><h2>AKIRA CORE</h2><p>Neural interface active</p></div>
          <div className="avatar-wrap"><div className="orbit orbit-one"/><div className="orbit orbit-two"/><AkiraAvatar state={avatarState} speakingLevel={avatarState === 'speaking' ? .6 : 0} highQuality={highQuality} accentColor="#65e7ff" autoBlink/></div>
          <div className="stage-bottom"><span><span className="tiny-dot"/> SYSTEM READY</span><span>3D RENDER · {highQuality ? 'HIGH' : 'BALANCED'}</span></div>
        </div>
        <div className="chat-panel"><div className="chat-heading"><div><h3>Conversation</h3><p>Talk to your AI assistant</p></div><button className={`voice-toggle ${voiceOn ? 'enabled' : ''}`} onClick={() => setVoiceOn(v => !v)}>{voiceOn ? <Volume2 size={16}/> : <VolumeX size={16}/>} Voice {voiceOn ? 'on' : 'off'}</button></div>
          <div className="messages">
            {!messages.length && <div className="welcome"><div className="welcome-icon"><Sparkles size={20}/></div><b>What are we building today?</b><p>Ask me about coding, research, learning or your next project.</p><div className="suggestions">{['Build a modern portfolio website','Explain Python functions in Banglish','Help me debug my code'].map(s => <button key={s} onClick={() => setInput(s)}>{s} <span>↗</span></button>)}</div></div>}
            {messages.map((m,i) => <div className={`message ${m.role}`} key={i}><div className="message-icon">{m.role === 'assistant' ? <Bot size={16}/> : 'R'}</div><div className="message-body"><small>{m.role === 'assistant' ? 'AKIRA' : 'YOU'}</small><p data-last-answer={m.role === 'assistant' && i === messages.length-1 ? 'true' : undefined}>{m.content || (loading && i === messages.length-1 ? 'Thinking…' : '')}</p>{m.role === 'assistant' && m.content && <button className="speak-btn" onClick={() => speak(m.content)}><Volume2 size={14}/> Listen</button>}</div></div>)}
            <div ref={bottomRef}/>
          </div>
          {error && <div className="error-banner">{error}<button onClick={() => setError('')}><X size={14}/></button></div>}
          <div className="composer"><textarea value={input} onChange={e => setInput(e.target.value)} onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(); } }} placeholder="Message AKIRA… (Enter to send, Shift + Enter for new line)" rows={1}/>{loading ? <button className="send-btn stop" onClick={stop}><CircleStop size={18}/></button> : <button className="send-btn" disabled={!canSend} onClick={sendMessage}><Send size={18}/></button>}</div>
          <div className="composer-foot"><span><Wifi size={12}/> Responses may vary by model</span><span>AKIRA can make mistakes. Verify important information.</span></div>
        </div>
        <footer>DESIGNED & ENGINEERED BY <b>MD RIYAD AHAMMED</b><span>© 2026 AKIRA AI</span></footer>
      </section>
    </main>
  </div>;
}
