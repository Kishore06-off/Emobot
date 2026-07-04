import React, { useState, useEffect, useRef, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { LineChart, LineChart, AreaChart, BarChart, PieChart, RadarChart, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { Card, CardContent, Typography, Box, Chip, LinearProgress, IconButton, Button, Dialog, DialogTitle, DialogContent, TextField, Switch, FormControlLabel, Slider, Tabs, Tab, Alert, AlertTitle } from '@mui/material';
import { Brain, Psychology, Timeline, TrendingUp, People, SentimentSatisfied, SentimentVeryDissatisfied } from 'lucide-react';
import { FiActivity, FiCpu, FiDatabase, FiHardDrive, FiWifi, FiAlertTriangle, FiRefreshCw } from 'react-icons/fi';

const EMOTION_CONFIG = {
  luminos: { label: "Luminos (Joy)", color: "#facc15", icon: "☀️", description: "Happiness and positive energy" },
  calmos: { label: "Calmos (Calm)", color: "#60a5fa", icon: "😌", description: "Peacefulness and tranquility" },
  rushite: { label: "Rushite (Alert)", color: "#f97316", icon: "⚡", description: "Alertness and energy" },
  tensin: { label: "Tensin (Stress)", color: "#ef4444", icon: "😰", description: "Tension and anxiety" },
  bondin: { label: "Bondin (Trust)", color: "#a855f7", icon: "💜", description: "Connection and attachment" }
};

const DEVELOPMENTAL_STAGES = {
  infancy: { 
    label: "Infancy (0-2 years)", 
    description: "Basic emotional responses, forming initial attachments",
    color: "#e3f2fd",
    ageRange: "0-2"
  },
  early_childhood: { 
    label: "Early Childhood (3-7 years)", 
    description: "Developing emotional vocabulary, learning basic social cues",
    color: "#90caf9",
    ageRange: "3-7"
  },
  play_age: { 
    label: "Play Age (7-12 years)", 
    description: "Complex emotions emerging, social learning active",
    color: "#43a047",
    ageRange: "7-12"
  },
  school_age: { 
    label: "School Age (12-18 years)", 
    description: "Abstract thinking, peer relationships important",
    color: "#2196f3",
    ageRange: "12-18"
  },
  adolescence: { 
    label: "Adolescence (18+ years)", 
    description: "Identity formation, emotional intensity peaks",
    color: "#9c27b0",
    ageRange: "18+"
  }
};

const EnhancedEmotionUI = () => {
  const [messages, setMessages] = useState([
    { id: 1, sender: 'bot', text: "Hello! I'm Emobot V3 Enhanced.", emotion: "calmos", timestamp: Date.now() }
  ]);
  
  const [inputText, setInputText] = useState("");
  const [emotions, setEmotions] = useState({
    luminos: 50, calmos: 50, rushite: 50, tensin: 50, bondin: 50
  });
  
  const [developmentalData, setDevelopmentalData] = useState(null);
  const [showDevelopmentalPanel, setShowDevelopmentalPanel] = useState(false);
  const [emotionHistory, setEmotionHistory] = useState([]);
  const [analysisData, setAnalysisData] = useState(null);
  const [showAnalysisPanel, setShowAnalysisPanel] = useState(false);
  const [userSettings, setUserSettings] = useState({
    enableAdvancedAnalysis: true,
    showEmotionWords: false,
    showConfidenceScores: true,
    theme: 'light',
    autoSave: true
  });
  
  const [connectionStatus, setConnectionStatus] = useState('disconnected');
  const [reconnectAttempts, setReconnectAttempts] = useState(0);
  const wsRef = useRef(null);
  const messagesEndRef = useRef(null);
  
  // Enhanced emotion analysis
  const [enhancedAnalysis, setEnhancedAnalysis] = useState(null);
  const [emotionWordBreakdown, setEmotionWordBreakdown] = useState({});
  const [contextualFactors, setContextualFactors] = useState({});
  const [performanceMetrics, setPerformanceMetrics] = useState({
    processingTime: 0,
    accuracy: 0,
    wordsProcessed: 0
  });

  // WebSocket connection with enhanced error handling
  const connectWebSocket = useCallback(() => {
    try {
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const wsUrl = `${protocol}//localhost:8000/ws/chat?session_id=${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
      
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;
      
      ws.onopen = () => {
        setConnectionStatus('connected');
        setReconnectAttempts(0);
        console.log('Enhanced Emotion UI connected to backend');
      };
      
      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          
          if (data.type === 'state') {
            const r = data.payload;
            setEmotions({
              luminos: r.luminos || 0,
              calmos: r.calmos || 0,
              rushite: r.rushite || 0,
              tensin: r.tensin || 0,
              bondin: r.bondin || 0
            });
            
            // Enhanced developmental data
            if (r._developmental_stage) {
              setDevelopmentalData({
                stage: r._developmental_stage,
                age: r._developmental_age,
                environment: r._environmental_type,
                personality: r._personality_traits,
                attachments: r._attachment_bonds,
                traumas: r._traumas
              });
            }
            
            // Enhanced emotion analysis
            if (data.payload._enhanced_analysis) {
              setEnhancedAnalysis(data.payload._enhanced_analysis);
              
              if (data.payload._emotion_word_breakdown) {
                setEmotionWordBreakdown(data.payload._emotion_word_breakdown);
              }
              
              if (data.payload._contextual_factors) {
                setContextualFactors(data.payload._contextual_factors);
              }
              
              if (data.payload._performance_metrics) {
                setPerformanceMetrics(data.payload._performance_metrics);
              }
            }
            
            // Update emotion history with enhanced data
            setEmotionHistory(prev => {
              const newMessage = {
                id: Date.now(),
                sender: 'bot',
                text: data.payload.text || 'No response text',
                emotion: data.payload.emotion || 'calmos',
                emotions: r,
                timestamp: Date.now(),
                enhancedAnalysis: data.payload._enhanced_analysis,
                wordBreakdown: data.payload._emotion_word_breakdown,
                contextualFactors: data.payload._contextual_factors
              };
              return [...prev.slice(-49), newMessage];
            });
            
          } else if (data.type === 'enhanced_analysis') {
            setEnhancedAnalysis(data.payload);
          } else if (data.type === 'chat') {
            const newMessage = {
              id: Date.now(),
              sender: data.payload.sender || 'user',
              text: data.payload.text,
              emotion: data.payload.emotion || 'calmos',
              timestamp: Date.now()
            };
            setMessages(prev => [...prev.slice(-49), newMessage]);
          } else if (data.type === 'error') {
            setConnectionStatus('error');
            setConnectionError(data.payload);
          } else if (data.type === 'performance_metrics') {
            setPerformanceMetrics(data.payload);
          }
        } catch (error) {
          console.error('Enhanced Emotion UI message parsing error:', error);
        }
      };
      
      ws.onclose = (event) => {
        setConnectionStatus('disconnected');
        if (!event.wasClean && reconnectAttempts < 5) {
          setTimeout(() => connectWebSocket(), 2000 * Math.pow(2, reconnectAttempts));
          setReconnectAttempts(prev => prev + 1);
        }
      };
      
      ws.onerror = (error) => {
        console.error('Enhanced Emotion UI WebSocket error:', error);
        setConnectionStatus('error');
        setConnectionError(error.message);
      };
      
      return ws;
    } catch (error) {
      console.error('Enhanced Emotion UI connection error:', error);
        setConnectionStatus('error');
        setConnectionError(error.message);
      }
    };
  }, [reconnectAttempts]);

  // Auto-reconnect with enhanced backoff
  useEffect(() => {
    if (connectionStatus === 'disconnected' && reconnectAttempts < 5) {
      const timer = setTimeout(() => {
        connectWebSocket();
      }, 2000 * Math.pow(2, reconnectAttempts));
      
      return () => clearTimeout(timer);
    };
  }, [connectionStatus, reconnectAttempts, connectWebSocket]);

  // Scroll to bottom for new messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSendMessage = useCallback(() => {
    if (inputText.trim() && connectionStatus === 'connected') {
      const message = {
        type: 'chat',
        payload: {
          text: inputText,
          timestamp: Date.now()
        }
      };
      
      wsRef.current?.send(JSON.stringify(message));
      setInputText('');
      setMessages(prev => [...prev, message]);
    }
  }, [inputText, connectionStatus, wsRef]);

  // Enhanced emotion visualization components
  const EmotionBar = ({ emotion, value, maxValue = 100 }) => (
    <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
      <Typography variant="body2" sx={{ mb: 0.5 }}>
        {EMOTION_CONFIG[emotion].label}
      </Typography>
      <Box sx={{ ml: 2, minWidth: 120 }}>
        <LinearProgress
          variant="determinate"
          value={value}
          maxValue={maxValue}
          sx={{
            height: 8,
            borderRadius: 4,
            backgroundColor: EMOTION_CONFIG[emotion].color,
            '& .MuiLinearProgress-bar': {
              backgroundColor: 'rgba(255, 255, 255, 0.3)'
            }
          }}
        />
        <Typography variant="caption" sx={{ ml: 1 }}>
          {value.toFixed(1)}%
        </Typography>
      </Box>
    </Box>
  );

  const DevelopmentalStageCard = ({ stage, age, environment }) => {
    const stageConfig = DEVELOPMENTAL_STAGES[stage];
    return (
      <Card sx={{ mb: 2, p: 2 }}>
        <CardContent>
          <Typography variant="h6" gutterBottom>
            Developmental Stage
          </Typography>
          <Typography variant="h4" color={stageConfig.color}>
            {stageConfig.label}
          </Typography>
          <Typography variant="body2" sx={{ mb: 1 }}>
            Age: {age} years | Environment: {environment}
          </Typography>
          <LinearProgress
            variant="determinate"
            value={age}
            maxValue={parseInt(stageConfig.ageRange.split('-')[1])}
            sx={{ mt: 1, height: 6 }}
          />
        </CardContent>
      </Card>
    );
  };

  const PersonalityTraits = ({ traits }) => (
    <Card sx={{ mb: 2 }}>
      <CardContent>
        <Typography variant="h6" gutterBottom>
          Personality Traits
        </Typography>
        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
          {Object.entries(traits).map(([trait, value]) => (
            <Box key={trait} sx={{ flex: 1, minWidth: 100 }}>
              <Typography variant="body2" sx={{ textTransform: 'capitalize' }}>
                {trait}:
              </Typography>
              <Box sx={{ ml: 1, flexGrow: 1 }}>
                <LinearProgress
                  variant="determinate"
                  value={value}
                  maxValue={1}
                  sx={{ height: 6 }}
                />
                <Typography variant="caption" sx={{ ml: 1 }}>
                  {(value * 100).toFixed(1)}%
                </Typography>
              </Box>
            </Box>
          ))}
        </Box>
      </CardContent>
    </Card>
  );

  const EmotionWordBreakdown = ({ breakdown }) => (
    <Card sx={{ mb: 2 }}>
      <CardContent>
        <Typography variant="h6" gutterBottom>
          Emotion Word Analysis
        </Typography>
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
          {Object.entries(breakdown).map(([word, analysis]) => (
            <Box key={word} sx={{ p: 1, border: 1, borderColor: 'divider.light' }}>
              <Typography variant="subtitle2" sx={{ fontWeight: 'bold' }}>
                {word}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Type: {analysis.emotion_type} | Intensity: {analysis.intensity}
              </Typography>
              <Typography variant="body2" sx={{ mt: 0.5 }}>
                Confidence: {(analysis.confidence * 100).toFixed(1)}%
              </Typography>
              {analysis.context && (
                <Typography variant="body2" sx={{ mt: 0.5 }}>
                  Context: {analysis.context}
                </Typography>
              )}
            </Box>
          ))}
        </Box>
      </CardContent>
    </Card>
  );

  const ContextualFactors = ({ factors }) => (
    <Card sx={{ mb: 2 }}>
      <CardContent>
        <Typography variant="h6" gutterBottom>
          Contextual Analysis
        </Typography>
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
          {Object.entries(factors).map(([factor, value]) => (
            <Box key={factor} sx={{ p: 1, border: 1, borderColor: 'divider.light' }}>
              <Typography variant="subtitle2">
                {factor.replace('_', ' ').toUpperCase()}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                {value}
              </Typography>
            </Box>
          ))}
        </Box>
      </CardContent>
    </Card>
  );

  const PerformanceMetrics = ({ metrics }) => (
    <Card sx={{ mb: 2 }}>
      <CardContent>
        <Typography variant="h6" gutterBottom>
          Performance Metrics
        </Typography>
        <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
          <Box>
            <Typography variant="body2">
              Processing Time: {metrics.processingTime.toFixed(2)}ms
            </Typography>
            <Typography variant="body2">
              Accuracy: {(metrics.accuracy * 100).toFixed(1)}%
            </Typography>
          </Box>
          <Box>
            <Typography variant="body2">
              Words Processed: {metrics.wordsProcessed}
            </Typography>
            <Typography variant="body2">
              Emotions Detected: {metrics.emotionsDetected}
            </Typography>
          </Box>
        </Box>
      </CardContent>
    </Card>
  );

  return (
    <Box sx={{ 
      bgcolor: 'background.default',
      minHeight: '100vh',
      p: 2,
      display: 'flex'
    }}>
      {/* Connection Status */}
      <Box sx={{ position: 'fixed', top: 20, right: 20, zIndex: 1000 }}>
        <Card sx={{ minWidth: 250 }}>
          <CardContent>
            <Typography variant="h6">
              Connection Status
            </Typography>
            <Box sx={{ display: 'flex', alignItems: 'center', mt: 1 }}>
              {connectionStatus === 'connected' ? (
                <FiActivity color="green" />
              ) : connectionStatus === 'connecting' ? (
                <FiCpu color="orange" />
              ) : (
                <FiWifi color="red" />
              )}
              <Typography variant="body2" sx={{ ml: 1 }}>
                {connectionStatus === 'connected' ? 'Connected' : 
                 connectionStatus === 'connecting' ? 'Connecting...' : 'Disconnected'}
              </Typography>
            </Box>
            {connectionError && (
              <Alert severity="error" sx={{ mt: 1 }}>
                {connectionError}
              </Alert>
            )}
          </CardContent>
        </Card>
      </Box>

      {/* Main Content */}
      <Box sx={{ flexGrow: 1, display: 'flex', gap: 2 }}>
        {/* Left Panel - Chat Interface */}
        <Box sx={{ flex: 1, minWidth: 350, maxWidth: 400 }}>
          <Card sx={{ height: 'calc(100vh - 120px)', display: 'flex', flexDirection: 'column' }}>
            <CardContent sx={{ flexGrow: 1, display: 'flex', flexDirection: 'column' }}>
              <Typography variant="h5" gutterBottom>
                Enhanced Emotion Chat
              </Typography>
              
              {/* Messages */}
              <Box sx={{ 
                flexGrow: 1, 
                overflowY: 'auto', 
                mb: 2,
                border: 1, 
                borderColor: 'divider.light',
                borderRadius: 1
              }}>
                {messages.slice(-20).map((message) => (
                  <Box key={message.id} sx={{ 
                    p: 1, 
                    borderBottom: 1, 
                    borderColor: 'divider.light'
                  }}>
                    <Typography variant="body2" color="text.secondary">
                      {message.sender}
                    </Typography>
                    <Typography variant="body1" sx={{ mt: 0.5 }}>
                      {message.text}
                    </Typography>
                    <Typography variant="caption" sx={{ mt: 0.5 }}>
                      {new Date(message.timestamp).toLocaleTimeString()}
                      {message.emotion && (
                        <Chip 
                          size="small" 
                          label={message.emotion}
                          sx={{ ml: 1, backgroundColor: EMOTION_CONFIG[message.emotion]?.color + '20' }}
                        />
                      )}
                    </Typography>
                  </Box>
                ))}
              </Box>
              
              {/* Input */}
              <Box sx={{ mt: 2, display: 'flex', gap: 1 }}>
                <TextField
                  fullWidth
                  multiline
                  minRows={3}
                  maxRows={5}
                  value={inputText}
                  onChange={(e) => setInputText(e.target.value)}
                  placeholder="Type your message..."
                  sx={{ '& .MuiOutlinedInput-root': { borderRadius: 2 } }}
                />
                <Button
                  variant="contained"
                  onClick={handleSendMessage}
                  disabled={!inputText.trim() || connectionStatus !== 'connected'}
                  sx={{ mt: 1 }}
                >
                  Send
                </Button>
              </Box>
            </CardContent>
          </Card>
        </Box>

        {/* Right Panel - Enhanced Visualization */}
        <Box sx={{ flex: 1, minWidth: 300, maxWidth: 500 }}>
          {/* Emotion Bars */}
          <Card sx={{ mb: 2 }}>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Real-time Emotions
              </Typography>
              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                {Object.entries(emotions).map(([emotion, value]) => (
                  <EmotionBar key={emotion} emotion={emotion} value={value} />
                ))}
              </Box>
            </CardContent>
          </Card>

          {/* Developmental Progress */}
          {developmentalData && (
            <Card sx={{ mb: 2 }}>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Developmental Progress
                </Typography>
                <DevelopmentalStageCard 
                  stage={developmentalData.stage}
                  age={developmentalData.age}
                  environment={developmentalData.environment}
                />
                {developmentalData.personality && (
                  <PersonalityTraits traits={developmentalData.personality} />
                )}
              </CardContent>
            </Card>
          )}

          {/* Enhanced Analysis Panel */}
          <Box sx={{ mb: 2 }}>
            <Button
              variant="outlined"
              onClick={() => setShowAnalysisPanel(!showAnalysisPanel)}
              startIcon={<Brain />}
              sx={{ mb: 1 }}
            >
              {showAnalysisPanel ? 'Hide Analysis' : 'Show Analysis'}
            </Button>
          </Box>

          {showAnalysisPanel && (
            <Card sx={{ mb: 2 }}>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Enhanced Emotion Analysis
                </Typography>
                
                {enhancedAnalysis && (
                  <>
                    <EmotionWordBreakdown breakdown={enhancedAnalysis.emotion_word_breakdown} />
                    
                    {contextualFactors && (
                      <ContextualFactors factors={enhancedAnalysis.contextual_factors} />
                    )}
                    
                    {performanceMetrics && (
                      <PerformanceMetrics metrics={performanceMetrics} />
                    )}
                  </>
                )}
              </CardContent>
            </Card>
          )}
        </Box>
      </Box>
    </Box>
  );
};

export default EnhancedEmotionUI;
