import React, { useState, useEffect, useRef } from "react";
import { motion as Motion, AnimatePresence } from "framer-motion";

const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";
const WS_BASE_URL = import.meta.env.VITE_WS_URL || "ws://localhost:8000/ws/chat";

const EMOTION_CONFIG = {
  luminos: { label: "Luminos (Joy)", color: "bg-yellow-400", hex: "#facc15" },
  calmos:  { label: "Calmos (Calm)", color: "bg-blue-400", hex: "#60a5fa" },
  rushite: { label: "Rushite (Alert)", color: "bg-orange-500", hex: "#f97316" },
  tensin:  { label: "Tensin (Stress)", color: "bg-red-500", hex: "#ef4444" },
  bondin:  { label: "Bondin (Trust)", color: "bg-purple-500", hex: "#a855f7" },
};

function getEmotionalStateLabel(e) {
  if (e.tensin > 80 && e.rushite > 80) return "Panicking & Overwhelmed";
  if (e.tensin > 70) return "Highly Stressed";
  if (e.bondin > 70 && e.calmos > 60) return "Deeply Connected & Calm";
  if (e.luminos > 70) return "Joyful & Energetic";
  if (e.calmos > 70) return "Peaceful & Balanced";
  if (e.rushite > 70) return "Alert & Restless";
  if (e.bondin < 30 && e.tensin > 60) return "Lonely & Anxious";
  return "Emotionally Stable";
}

export default function EmobotUI() {
  const [messages, setMessages] = useState([
    { id: 1, sender: "bot", text: "Hello. I am Emobot", emotion: "calmos" }
  ]);
  const [inputText, setInputText] = useState("");
  
  const [emotions, setEmotions] = useState({ luminos: 50, calmos: 50, rushite: 50, tensin: 50, bondin: 50 });
  const [history, setHistory] = useState([50, 50, 50, 50, 50, 50, 50, 50, 50, 50]);

  const [developmentalData, setDevelopmentalData] = useState(null);
  const [connectionError, setConnectionError] = useState(null);
  const [sessionId, setSessionId] = useState(null);
  const [status, setStatus] = useState("Connecting...");

  const messagesEndRef = useRef(null);
  const wsRef = useRef(null);
  const reconnectAttemptsRef = useRef(0);
  const reconnectTimeoutRef = useRef(null);

  useEffect(() => { messagesEndRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages]);

  useEffect(() => {
    let cancelled = false;

    const ensureSession = async () => {
      if (sessionId) return sessionId;

      const response = await fetch(`${API_BASE_URL}/api/session/create`, { method: "POST" });
      if (!response.ok) {
        throw new Error("Could not create an Emobot session.");
      }

      const session = await response.json();
      if (!session.session_id) {
        throw new Error("Backend did not return a session id.");
      }

      if (!cancelled) {
        setSessionId(session.session_id);
      }
      return null;
    };

    const connectWebSocket = async () => {
      try {
        const activeSessionId = await ensureSession();
        if (cancelled || !activeSessionId) return;

        const wsUrl = `${WS_BASE_URL}?session_id=${activeSessionId}`;
        
        wsRef.current = new WebSocket(wsUrl);
        setConnectionError(null);
        
        wsRef.current.onopen = () => {
          setStatus("Online (Idle)");
          reconnectAttemptsRef.current = 0;
        };
        
        wsRef.current.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data);
            
            if (data.type === "state") {
              const r = data.payload;
              // Backend now sends 0-100 scale directly
              setEmotions({ 
                luminos: r.luminos, 
                calmos: r.calmos, 
                rushite: r.rushite, 
                tensin: r.tensin, 
                bondin: r.bondin 
              });
              
              // Update developmental data if available
              if (r._developmental_stage) {
                setDevelopmentalData({
                  stage: r._developmental_stage,
                  age: r._developmental_age,
                  environment: r._environmental_type
                });
              }
              
              const avg = Object.values({luminos: r.luminos, calmos: r.calmos, rushite: r.rushite, tensin: r.tensin, bondin: r.bondin}).reduce((a,b)=>a+b,0)/5;
              setHistory(prev => [...prev.slice(-9), avg]);
              
            } else if (data.type === "chat") {
              setStatus("Online (Idle)");
              setMessages(prev => {
                const f = prev.filter(m => m.id !== "temp-typing");
                return [...f, { id: Date.now(), sender: data.payload.sender, text: data.payload.text, emotion: data.payload.emotion || "calmos" }];
              });
              
            } else if (data.type === "error") {
              setStatus("Error");
              setConnectionError(data.payload);
              setMessages(prev => {
                const f = prev.filter(m => m.id !== "temp-typing");
                return [...f, { id: Date.now(), sender: "system", text: `Error: ${data.payload}`, emotion: "tensin" }];
              });
              
            } else if (data.type === "log") {
              // Handle log messages if needed
              console.log("Bot log:", data.payload);
              
            } else {
              console.warn("Unknown message type:", data.type);
            }
            
          } catch (parseError) {
            console.error("Failed to parse WebSocket message:", parseError);
            setConnectionError("Failed to parse server message");
          }
        };
        
        wsRef.current.onclose = (event) => {
          setStatus("Disconnected");
          if (!event.wasClean && reconnectAttemptsRef.current < 5) {
            setConnectionError("Connection lost. Attempting to reconnect...");
            reconnectAttemptsRef.current += 1;
            reconnectTimeoutRef.current = setTimeout(() => {
              connectWebSocket();
            }, 2000 * Math.pow(2, reconnectAttemptsRef.current - 1));
          } else if (reconnectAttemptsRef.current >= 5) {
            setConnectionError("Failed to reconnect after multiple attempts. Please refresh the page.");
          }
        };
        
        wsRef.current.onerror = (error) => {
          setStatus("Error");
          setConnectionError("WebSocket connection error");
          console.error("WebSocket error:", error);
        };
        
      } catch (error) {
        console.error("Failed to create WebSocket connection:", error);
        setConnectionError("Failed to connect to server");
        setStatus("Error");
      }
    };
    
    connectWebSocket();
    
    return () => {
      cancelled = true;
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
      }
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [sessionId]);

  const handleSendMessage = (e) => {
    e.preventDefault();
    if (!inputText.trim()) return;
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
      alert("Cannot send message: Emobot's core backend is currently offline.");
      return;
    }
    setStatus("Thinking...");
    setMessages(prev => [...prev, { id: Date.now(), sender: "user", text: inputText }]);
    wsRef.current.send(JSON.stringify({ type: "chat", text: inputText }));
    setMessages(prev => [...prev, { id: "temp-typing", sender: "bot", text: "...", emotion: dominantEmotion }]);
    setInputText("");
  };

  const isStressed = emotions.tensin > 70;
  const heartbeatDuration = Math.max(0.5, 4 - (emotions.rushite / 25));
  const dominantEmotion = Object.keys(emotions).reduce((a, b) => emotions[a] > emotions[b] ? a : b) || "calmos";

  const t = Object.values(emotions).reduce((sum, val) => sum + val, 0) || 1;
  const bgStyle = {
    background: "radial-gradient(circle at center, " + 
      "rgba(250,204,21," + (emotions.luminos/t).toFixed(2) + "), " +
      "rgba(96,165,250," + (emotions.calmos/t).toFixed(2) + "), " +
      "rgba(239,68,68," + (emotions.tensin/t).toFixed(2) + "), " +
      "rgba(168,85,247," + (emotions.bondin/t).toFixed(2) + "), " +
      "#030712 100%)"
  };

  return (
    <div className="flex flex-col h-screen w-full bg-gray-950 text-gray-100 overflow-hidden relative transition-colors duration-1000">
      
      <AnimatePresence>
        {isStressed && (
          <Motion.div 
            initial={{ opacity: 0 }} animate={{ opacity: [0.1, 0.3, 0.1] }} exit={{ opacity: 0 }}
            transition={{ duration: 0.5, repeat: Infinity }}
            className="absolute inset-0 bg-red-600 pointer-events-none z-50 mix-blend-color-burn" 
          />
        )}
      </AnimatePresence>

      <div className="absolute inset-0 opacity-25 pointer-events-none transition-all duration-1000 blur-[100px]" style={bgStyle}></div>

      {/* HEADER: BIG TEXT */}
      <div className="relative z-10 w-full pt-10 pb-4 flex flex-col items-center">
         <Motion.h1 
           key={getEmotionalStateLabel(emotions)}
           initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }}
           className="text-5xl font-black tracking-tight text-white mb-2"
         >
           {getEmotionalStateLabel(emotions)}
         </Motion.h1>
         <div className="text-sm font-mono text-gray-400 flex items-center gap-2">
            <span className="relative flex h-3 w-3"><span className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${EMOTION_CONFIG[dominantEmotion].color}`}></span><span className={`relative inline-flex rounded-full h-3 w-3 ${EMOTION_CONFIG[dominantEmotion].color}`}></span></span>
            {status}
         </div>
         {connectionError && (
           <div className="mt-2 text-xs font-mono text-red-300">{connectionError}</div>
         )}
         {developmentalData && (
           <div className="mt-2 text-xs font-mono text-gray-500">
             Stage: {developmentalData.stage} / Age: {developmentalData.age}
           </div>
         )}
      </div>

      <div className="relative z-10 flex w-full max-w-[1600px] mx-auto px-6 pb-6 gap-8 h-full min-h-0 flex-row">
        
        {/* Left: Chat */}
        <Motion.div 
          className="flex flex-col flex-1 bg-white/5 backdrop-blur-xl border border-white/10 rounded-[2rem] shadow-2xl relative z-20"
          animate={{ x: isStressed ? [0, -3, 3, -3, 3, 0] : 0 }}
          transition={{ duration: 0.1, repeat: isStressed ? Infinity : 0, repeatDelay: 1 }}
        >
          <div className="flex-1 overflow-y-auto p-6 space-y-6 scroll-smooth pr-4 [&::-webkit-scrollbar]:w-1 [&::-webkit-scrollbar-thumb]:bg-white/10 [&::-webkit-scrollbar-thumb]:rounded-full">
            <AnimatePresence initial={false}>
              {messages.map((m) => (
                <Motion.div
                  key={m.id} initial={{ opacity: 0, y: 15, scale: 0.95 }} animate={{ opacity: 1, y: 0, scale: 1 }} transition={{ type: "spring", stiffness: 200, damping: 15 }}
                  className={`flex ${m.sender === "user" ? "justify-end" : "justify-start"}`}
                >
                  <div className={`max-w-[85%] px-[1.5rem] py-[1rem] rounded-3xl ${
                    m.sender === "user" 
                      ? "bg-white/10 border border-white/20 rounded-tr-sm text-gray-100"
                      : "bg-gray-900/90 border border-white/10 rounded-tl-sm shadow-xl"
                  }`}>
                    <div className="leading-relaxed whitespace-pre-wrap font-medium">
                        {m.text === "..." ? (
                          <div className="flex gap-2 py-2 items-center"><Motion.div animate={{y: [0, -5, 0]}} transition={{duration: 0.6, repeat: Infinity, delay: 0}} className="w-2 h-2 bg-gray-400 rounded-full" /><Motion.div animate={{y: [0, -5, 0]}} transition={{duration: 0.6, repeat: Infinity, delay: 0.2}} className="w-2 h-2 bg-gray-400 rounded-full" /><Motion.div animate={{y: [0, -5, 0]}} transition={{duration: 0.6, repeat: Infinity, delay: 0.4}} className="w-2 h-2 bg-gray-400 rounded-full" /></div>
                        ) : m.text}
                     </div>
                  </div>
                </Motion.div>
              ))}
            </AnimatePresence>
            <div ref={messagesEndRef} />
          </div>

          <div className="p-4 border-t border-white/10">
            <form onSubmit={handleSendMessage} className="relative flex items-center">
              <input type="text" value={inputText} onChange={(e) => setInputText(e.target.value)} placeholder="Message your Agent..." className="w-full bg-white/5 border border-white/10 rounded-full py-4 pl-6 pr-16 text-gray-100 placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-white/20 transition-all font-medium" />
              <button type="submit" className="absolute right-2 p-3 bg-white/5 hover:bg-white/10 rounded-full transition-colors text-white">Send</button>
            </form>
          </div>
        </Motion.div>

        {/* Center: Glowing Visual Brain */}
        <div className="w-[300px] flex items-center justify-center relative flex-shrink-0 z-0">
           <Motion.div 
            className={`absolute rounded-full filter blur-[50px] mix-blend-screen opacity-80 ${EMOTION_CONFIG[dominantEmotion].color}`}
            animate={{ scale: [1, 1.1 + (emotions.rushite/200), 1], opacity: [0.6, 0.9, 0.6] }}
            transition={{ duration: heartbeatDuration, repeat: Infinity, ease: "easeInOut" }}
            style={{ width: "250px", height: "250px" }}
          />
          <Motion.div 
            className="w-[120px] h-[120px] rounded-full bg-black/40 backdrop-blur-xl border border-white/20 shadow-[0_0_50px_rgba(255,255,255,0.1)] flex items-center justify-center relative z-10"
            animate={{
              x: emotions.rushite > 70 ? ["-2px", "2px", "-2px"] : ["0px", "0px"],
              y: emotions.rushite > 70 ? ["-2px", "2px", "-2px"] : ["0px", "0px"],
            }}
            transition={{ duration: 0.1, repeat: Infinity }}
          >
             <span className="text-[10px] uppercase tracking-widest text-gray-400 font-bold mix-blend-plus-lighter">Core Active</span>
          </Motion.div>
        </div>

        {/* Right: Dashboard & Evolution Graph */}
        <div className="w-[340px] flex flex-col gap-6 flex-shrink-0 z-20">
          
          <div className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-[2rem] p-8">
            <h2 className="text-[10px] font-bold tracking-[0.2em] text-gray-400 uppercase mb-8">Liquid Factors</h2>
            <div className="space-y-6">
              {Object.entries(EMOTION_CONFIG).map(([key, config]) => (
                <div key={key} className="group">
                  <div className="flex justify-between items-center text-xs font-semibold text-gray-400 mb-2">
                    <span className="flex items-center gap-2">
                       <span className={`w-2 h-2 rounded-full ${config.color} shadow-[0_0_5px_${config.hex}]`}></span>
                       {config.label.split(" ")[0]}
                    </span>
                  </div>
                  <div className="h-1 w-full bg-white/5 rounded-full overflow-hidden relative">
                    <Motion.div 
                      className={`absolute top-0 left-0 h-full ${config.color}`}
                      style={{ boxShadow: `0 0 10px ${config.hex}`}}
                      initial={{ width: 0 }}
                      animate={{ width: `${emotions[key]}%` }}
                      transition={{ type: "spring", stiffness: 100, damping: 20 }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-[2rem] p-8 flex-1 flex flex-col items-center justify-center relative overflow-hidden group min-h-[200px]">
             <h2 className="text-[10px] font-bold tracking-[0.2em] text-gray-400 uppercase mb-4 w-full">Evolution (Time)</h2>
             <div className="w-full flex-1 relative flex items-end justify-center">
               <svg viewBox="0 0 100 100" preserveAspectRatio="none" className="absolute inset-0 w-full h-full overflow-visible drop-shadow-xl">
                  <defs>
                    <linearGradient id="grad" x1="0%" y1="100%" x2="0%" y2="0%">
                      <stop offset="0%" stopColor={EMOTION_CONFIG[dominantEmotion].hex} stopOpacity="0.2" />
                      <stop offset="100%" stopColor={EMOTION_CONFIG[dominantEmotion].hex} stopOpacity="1" />
                    </linearGradient>
                  </defs>
                  <Motion.path 
                    fill="none" stroke="url(#grad)" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" 
                    animate={{ d: `M ${history.map((val, i) => `${i * 11},${100 - val}`).join(" L ")}` }}
                    transition={{ type: "spring", bounce: 0, duration: 0.5 }}
                  />
               </svg>
             </div>
             <div className="w-full text-center mt-4">
                <span className="px-3 py-1 rounded-full bg-white/5 border border-white/10 text-[9px] uppercase tracking-widest text-gray-500 font-bold">Past 10 Cycles</span>
             </div>
          </div>

        </div>
      </div>
    </div>
  );
}
