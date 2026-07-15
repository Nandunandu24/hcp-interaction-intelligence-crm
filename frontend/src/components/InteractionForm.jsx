import React, { useState, useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { Plus, X, Save, Trash2, Calendar, User, BookOpen, AlertCircle, Sparkles } from 'lucide-react';
import {
  setFormField,
  clearForm,
  saveInteraction,
  fetchHCPs,
  setSaveStatus
} from '../redux/interactionSlice';
import { addLocalSystemMessage } from '../redux/chatSlice';

export default function InteractionForm() {
  const dispatch = useDispatch();
  const { form, hcps, saveStatus, error } = useSelector((state) => state.interaction);
  
  // Local state for adders
  const [hcpFilter, setHcpFilter] = useState('');
  const [newAttendee, setNewAttendee] = useState('');
  const [newMaterial, setNewMaterial] = useState('');
  const [newSampleName, setNewSampleName] = useState('');
  const [newSampleQty, setNewSampleQty] = useState(1);
  const [showHcpDropdown, setShowHcpDropdown] = useState(false);

  useEffect(() => {
    dispatch(fetchHCPs());
  }, [dispatch]);

  // Handle standard input change
  const handleChange = (field, value) => {
    dispatch(setFormField({ field, value }));
  };

  // Search/Filter HCPs
  const filteredHcps = hcps.filter(hcp =>
    hcp.name.toLowerCase().includes(hcpFilter.toLowerCase()) ||
    hcp.specialty.toLowerCase().includes(hcpFilter.toLowerCase()) ||
    hcp.hcp_code.toLowerCase().includes(hcpFilter.toLowerCase())
  );

  // Selected HCP object
  const selectedHcp = hcps.find(hcp => String(hcp.id) === String(form.hcp_id));

  useEffect(() => {
    if (selectedHcp) {
      setHcpFilter(selectedHcp.name);
    } else {
      setHcpFilter('');
    }
  }, [form.hcp_id, selectedHcp]);

  // Add items
  const handleAddAttendee = () => {
    if (newAttendee.trim()) {
      const updated = [...form.attendees, newAttendee.trim()];
      handleChange('attendees', updated);
      setNewAttendee('');
    }
  };

  const handleAddMaterial = () => {
    if (newMaterial.trim()) {
      const updated = [...form.materials_shared, newMaterial.trim()];
      handleChange('materials_shared', updated);
      setNewMaterial('');
    }
  };

  const handleAddSample = () => {
    if (newSampleName.trim() && newSampleQty > 0) {
      const updated = [
        ...form.samples_distributed,
        { name: newSampleName.trim(), quantity: parseInt(newSampleQty) }
      ];
      handleChange('samples_distributed', updated);
      setNewSampleName('');
      setNewSampleQty(1);
    }
  };

  // Remove items
  const handleRemoveAttendee = (index) => {
    const updated = form.attendees.filter((_, i) => i !== index);
    handleChange('attendees', updated);
  };

  const handleRemoveMaterial = (index) => {
    const updated = form.materials_shared.filter((_, i) => i !== index);
    handleChange('materials_shared', updated);
  };

  const handleRemoveSample = (index) => {
    const updated = form.samples_distributed.filter((_, i) => i !== index);
    handleChange('samples_distributed', updated);
  };

  // Submit Handler
  const handleSubmit = (e) => {
    e.preventDefault();
    if (!form.hcp_id) {
      alert('Please select a Healthcare Professional (HCP)');
      return;
    }
    
    dispatch(saveInteraction(form))
      .unwrap()
      .then((res) => {
        dispatch(addLocalSystemMessage(`Interaction logged successfully! Database ID: #${res.id}`));
        setTimeout(() => {
          dispatch(setSaveStatus('idle'));
        }, 3000);
      })
      .catch((err) => {
        console.error("Save error:", err);
      });
  };

  const handleClear = () => {
    dispatch(clearForm());
  };

  return (
    <form onSubmit={handleSubmit} className="form-panel">
      {/* Save status indicators */}
      {saveStatus === 'success' && (
        <div style={{ padding: '0.75rem', borderRadius: '6px', backgroundColor: '#ecfdf5', color: '#047857', border: '1px solid #a7f3d0', fontSize: '0.85rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <Sparkles size={16} /> Interaction saved to PostgreSQL successfully!
        </div>
      )}
      {saveStatus === 'failed' && (
        <div style={{ padding: '0.75rem', borderRadius: '6px', backgroundColor: '#fef2f2', color: '#b91c1c', border: '1px solid #fca5a5', fontSize: '0.85rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <AlertCircle size={16} /> {error || 'Error saving interaction'}
        </div>
      )}

      {/* HCP Section */}
      <div className="card">
        <div className="card-title">
          <User size={18} /> HCP Identification
        </div>
        <div className="form-grid">
          {/* Search/Select HCP */}
          <div className="form-group full-width" style={{ position: 'relative' }}>
            <label htmlFor="hcp-search">Healthcare Professional (HCP) *</label>
            <input
              id="hcp-search"
              type="text"
              placeholder="Type to search HCPs by name or specialty..."
              value={hcpFilter}
              onChange={(e) => {
                setHcpFilter(e.target.value);
                setShowHcpDropdown(true);
                if (!e.target.value) {
                  handleChange('hcp_id', '');
                }
              }}
              onFocus={() => setShowHcpDropdown(true)}
              autoComplete="off"
            />
            {showHcpDropdown && (
              <div style={{
                position: 'absolute',
                top: '100%',
                left: 0,
                right: 0,
                backgroundColor: 'white',
                border: '1px solid #cbd5e1',
                borderRadius: '6px',
                zIndex: 10,
                maxHeight: '200px',
                overflowY: 'auto',
                boxShadow: '0 4px 6px -1px rgba(0,0,0,0.1)'
              }}>
                {filteredHcps.length > 0 ? (
                  filteredHcps.map(hcp => (
                    <div
                      key={hcp.id}
                      style={{
                        padding: '0.5rem 0.75rem',
                        cursor: 'pointer',
                        borderBottom: '1px solid #f1f5f9',
                        backgroundColor: String(form.hcp_id) === String(hcp.id) ? '#eff6ff' : 'white',
                        fontSize: '0.85rem'
                      }}
                      onMouseDown={() => {
                        handleChange('hcp_id', String(hcp.id));
                        setHcpFilter(hcp.name);
                        setShowHcpDropdown(false);
                      }}
                      className="hcp-option"
                    >
                      <div style={{ fontWeight: 600 }}>{hcp.name} ({hcp.hcp_code})</div>
                      <div style={{ fontSize: '0.75rem', color: '#64748b' }}>{hcp.specialty} • {hcp.organization}</div>
                    </div>
                  ))
                ) : (
                  <div style={{ padding: '0.5rem 0.75rem', fontSize: '0.85rem', color: '#64748b' }}>No HCPs match your search query</div>
                )}
              </div>
            )}
            {selectedHcp && (
              <div style={{ marginTop: '0.5rem', fontSize: '0.8rem', color: '#2563eb', backgroundColor: '#eff6ff', padding: '0.4rem 0.6rem', borderRadius: '4px', display: 'flex', justifyContent: 'space-between' }}>
                <span><strong>Specialty:</strong> {selectedHcp.specialty} | <strong>Org:</strong> {selectedHcp.organization}</span>
                <span style={{ fontWeight: 'bold' }}>Mapped</span>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Interaction Basics */}
      <div className="card">
        <div className="card-title">
          <Calendar size={18} /> Interaction Metadata
        </div>
        <div className="form-grid">
          <div className="form-group">
            <label htmlFor="int-type">Interaction Type *</label>
            <select
              id="int-type"
              value={form.interaction_type}
              onChange={(e) => handleChange('interaction_type', e.target.value)}
            >
              <option value="Meeting">Meeting</option>
              <option value="Call">Call</option>
              <option value="Virtual Meeting">Virtual Meeting</option>
              <option value="Conference">Conference</option>
              <option value="Email">Email</option>
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="int-date">Date *</label>
            <input
              id="int-date"
              type="date"
              value={form.interaction_date}
              onChange={(e) => handleChange('interaction_date', e.target.value)}
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="int-time">Time</label>
            <input
              id="int-time"
              type="time"
              value={form.interaction_time}
              onChange={(e) => handleChange('interaction_time', e.target.value)}
            />
          </div>

          <div className="form-group">
            <label htmlFor="int-sentiment">Observed Sentiment</label>
            <select
              id="int-sentiment"
              value={form.sentiment}
              onChange={(e) => handleChange('sentiment', e.target.value)}
            >
              <option value="Positive">Positive</option>
              <option value="Neutral">Neutral</option>
              <option value="Negative">Negative</option>
            </select>
          </div>

          <div className="form-group full-width">
            <label htmlFor="attendee-input">Attendees (Other than HCP)</label>
            <div className="dynamic-adder-row">
              <input
                id="attendee-input"
                type="text"
                placeholder="Attendee name..."
                value={newAttendee}
                onChange={(e) => setNewAttendee(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), handleAddAttendee())}
              />
              <button type="button" className="btn btn-secondary" onClick={handleAddAttendee}>
                <Plus size={16} /> Add
              </button>
            </div>
            <div className="item-badge-list">
              {form.attendees.map((attendee, idx) => (
                <span key={idx} className="item-badge">
                  {attendee}
                  <button type="button" onClick={() => handleRemoveAttendee(idx)}>
                    <X size={12} />
                  </button>
                </span>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Discussion Details */}
      <div className="card">
        <div className="card-title">
          <BookOpen size={18} /> Discussion & Outcomes
        </div>
        <div className="form-grid">
          <div className="form-group full-width">
            <label htmlFor="int-topics">Topics Discussed *</label>
            <textarea
              id="int-topics"
              rows={3}
              placeholder="Describe products, therapeutic indications, patient adherence, etc..."
              value={form.topics_discussed}
              onChange={(e) => handleChange('topics_discussed', e.target.value)}
              required
            />
          </div>

          <div className="form-group full-width">
            <label htmlFor="int-outcomes">Outcomes</label>
            <textarea
              id="int-outcomes"
              rows={2}
              placeholder="What was the result of this discussion?"
              value={form.outcomes}
              onChange={(e) => handleChange('outcomes', e.target.value)}
            />
          </div>

          <div className="form-group full-width">
            <label htmlFor="material-input">Materials Shared</label>
            <div className="dynamic-adder-row">
              <input
                id="material-input"
                type="text"
                placeholder="CardioPlus Brochure, Clinical Studies study..."
                value={newMaterial}
                onChange={(e) => setNewMaterial(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), handleAddMaterial())}
              />
              <button type="button" className="btn btn-secondary" onClick={handleAddMaterial}>
                <Plus size={16} /> Add
              </button>
            </div>
            <div className="item-badge-list">
              {form.materials_shared.map((material, idx) => (
                <span key={idx} className="item-badge">
                  {material}
                  <button type="button" onClick={() => handleRemoveMaterial(idx)}>
                    <X size={12} />
                  </button>
                </span>
              ))}
            </div>
          </div>

          <div className="form-group full-width">
            <label htmlFor="sample-name">Samples Distributed</label>
            <div className="dynamic-adder-row">
              <input
                id="sample-name"
                style={{ flex: 2 }}
                type="text"
                placeholder="Product/sample name..."
                value={newSampleName}
                onChange={(e) => setNewSampleName(e.target.value)}
              />
              <input
                style={{ flex: 1 }}
                type="number"
                min={1}
                value={newSampleQty}
                onChange={(e) => setNewSampleQty(e.target.value)}
                placeholder="Qty"
              />
              <button type="button" className="btn btn-secondary" onClick={handleAddSample}>
                <Plus size={16} /> Add
              </button>
            </div>
            <div className="item-badge-list">
              {form.samples_distributed.map((sample, idx) => (
                <span key={idx} className="item-badge">
                  {sample.name} ({sample.quantity})
                  <button type="button" onClick={() => handleRemoveSample(idx)}>
                    <X size={12} />
                  </button>
                </span>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Follow ups */}
      <div className="card">
        <div className="card-title">
          <Calendar size={18} /> Follow-up Action Plan
        </div>
        <div className="form-grid">
          <div className="form-group full-width">
            <label htmlFor="int-followups">Follow-up Actions</label>
            <textarea
              id="int-followups"
              rows={2}
              placeholder="What actions are agreed upon next?"
              value={form.follow_up_actions}
              onChange={(e) => handleChange('follow_up_actions', e.target.value)}
            />
          </div>

          {form.ai_summary && (
            <div className="form-group full-width">
              <label style={{ display: 'flex', alignItems: 'center', gap: '0.25rem', color: '#2563eb' }}>
                <Sparkles size={14} /> AI Generated Summary & Suggestions
              </label>
              <div style={{
                padding: '0.75rem',
                backgroundColor: '#f8fafc',
                border: '1px solid #e2e8f0',
                borderRadius: '6px',
                fontSize: '0.85rem',
                color: '#334155',
                lineHeight: 1.4
              }}>
                {form.ai_summary}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Buttons */}
      <div className="flex gap-2 justify-between" style={{ marginTop: '0.5rem' }}>
        <button type="button" className="btn btn-secondary" onClick={handleClear}>
          <Trash2 size={16} /> Clear Form
        </button>
        <button type="submit" className="btn btn-primary" disabled={saveStatus === 'loading'}>
          <Save size={16} /> {saveStatus === 'loading' ? 'Saving...' : 'Save Interaction'}
        </button>
      </div>
    </form>
  );
}
