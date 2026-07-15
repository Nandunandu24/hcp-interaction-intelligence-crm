import React, { useState, useRef, useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { Send, Sparkles, Check, CheckSquare, Edit, RefreshCw } from 'lucide-react';
import {
  sendMessageToAgent,
  addLocalUserMessage,
  addLocalSystemMessage,
  clearChat,
  setPendingConfirmation
} from '../redux/chatSlice';
import { saveInteraction, clearForm } from '../redux/interactionSlice';

export default function AIAssistant() {
  const dispatch = useDispatch();
  const { messages, sessionId, loading, pendingConfirmation, error } = useSelector((state) => state.chat);
  const { form } = useSelector((state) => state.interaction);
  const [input, setInput] = useState('');
  
  const chatEndRef = useRef(null);

  // Auto-scroll to bottom
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const handleSend = () => {
    if (!input.trim() || loading) return;
    
    const messageText = input;
    setInput('');
    
    // Add user message to local state
    dispatch(addLocalUserMessage(messageText));
    
    // Call agent API
    dispatch(sendMessageToAgent({ message: messageText, sessionId }));
  };

  // Confirm Log Handler
  const handleConfirmLog = () => {
    if (!form.hcp_id) {
      alert("No HCP selected. Please map or select an HCP on the left form before confirming.");
      return;
    }
    
    // Submit the populated form state
    dispatch(saveInteraction(form))
      .unwrap()
      .then((res) => {
        dispatch(addLocalSystemMessage(`Interaction logged successfully! Database ID: #${res.id}`));
      })
      .catch((err) => {
        dispatch(addLocalSystemMessage(`Failed to log interaction: ${err}`));
      });
  };

  // Reset Chat and Form
  const handleReset = () => {
    dispatch(clearChat());
    dispatch(clearForm());
  };

  // Render text messages with markdown bullet points styled nicely
  const formatMessageText = (text) => {
    if (!text) return '';
    
    // Convert ### Headers
    let formatted = text.replace(/### (.*?)\n/g, '<h4 style="margin-top: 0.5rem; margin-bottom: 0.25rem; font-weight: 600; color: #1e293b;">$1</h4>');
    // Convert Bold **text**
    formatted = formatted.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    // Convert bullet lists -* or * or +
    formatted = formatted.replace(/^- (.*?)$/gm, '<li style="margin-left: 1rem; list-style-type: disc;">$1</li>');
    
    // Wrap lists in <ul>
    if (formatted.includes('<li')) {
      // Very basic wrapping
      // We will just let standard HTML render
    }
    
    return <div dangerouslySetInnerHTML={{ __html: formatted }} />;
  };

  return (
    <div className="chat-panel">
      {/* Chat Header */}
      <div className="chat-header">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <h3>AI Assistant</h3>
            <p>Log interactions via natural chat</p>
          </div>
          <button
            title="Reset Chat & Form"
            style={{
              background: 'transparent',
              border: 'none',
              cursor: 'pointer',
              color: '#64748b',
              padding: '0.25rem'
            }}
            onClick={handleReset}
          >
            <RefreshCw size={16} />
          </button>
        </div>
      </div>

      {/* Chat Messages History */}
      <div className="chat-history">
        {messages.map((msg) => (
          <div key={msg.id} className={`chat-message ${msg.sender}`}>
            <div className="message-bubble">
              {msg.sender === 'assistant' && (
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.25rem', fontSize: '0.75rem', color: '#2563eb', fontWeight: 600, marginBottom: '0.35rem' }}>
                  <Sparkles size={12} /> HCP Intelligent Agent
                </div>
              )}
              {msg.sender === 'user' ? msg.text : formatMessageText(msg.text)}
              
              {/* Extra Interactive Cards in AI responses */}
              {msg.sender === 'assistant' && msg.id !== 'initial' && pendingConfirmation && msg === messages[messages.length - 1] && (
                <div className="chat-action-container">
                  <button
                    className="btn btn-success"
                    style={{ fontSize: '0.8rem', padding: '0.4rem 0.75rem', flex: 1 }}
                    onClick={handleConfirmLog}
                  >
                    <Check size={14} /> Confirm & Log
                  </button>
                  <button
                    className="btn btn-secondary"
                    style={{ fontSize: '0.8rem', padding: '0.4rem 0.75rem', flex: 1 }}
                    onClick={() => {
                      dispatch(setPendingConfirmation(false));
                      dispatch(addLocalSystemMessage("You can now review and edit the details directly in the form on the left, then click 'Save Interaction'."));
                    }}
                  >
                    <Edit size={14} /> Edit Details
                  </button>
                </div>
              )}
            </div>
            <div className="message-time">{msg.timestamp}</div>
          </div>
        ))}

        {loading && (
          <div className="chat-message assistant">
            <div className="message-bubble">
              <div className="typing-loader">
                <span></span>
                <span></span>
                <span></span>
              </div>
            </div>
          </div>
        )}
        <div ref={chatEndRef} />
      </div>

      {/* Chat Input Bar */}
      <div className="chat-input-area">
        <input
          type="text"
          placeholder="Describe interaction..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSend()}
          disabled={loading}
        />
        <button onClick={handleSend} disabled={!input.trim() || loading}>
          <Send size={16} />
        </button>
      </div>
    </div>
  );
}
