'use client';

import { useState } from 'react';

interface EmergencyCardModalProps {
  onClose: () => void;
}

export function EmergencyCardModal({ onClose }: EmergencyCardModalProps) {
  const [showForm, setShowForm] = useState(true);
  const [cardData, setCardData] = useState<any>(null);
  const [key, setKey] = useState('');
  const [error, setError] = useState('');

  const titles = {
    en: { title: 'Emergency Card', subtitle: 'Secure medical info released only on scan', create: 'Create Card', access: 'Access Card', bloodGroup: 'Blood Group', allergies: 'Allergies', emergencyContact: 'Emergency Contact', phone: 'Phone', conditions: 'Medical Conditions', medications: 'Medications', encryptionKey: 'Encryption Key (remember this!)', submit: 'Save', decrypt: 'Decrypt', cancel: 'Cancel' },
    hi: { title: 'आपातकालीन कार्ड', subtitle: 'स्कैन पर ही जारी सुरक्षित मेडिकल जानकारी', create: 'कार्ड बनाएं', access: 'कार्ड एक्सेस करें', bloodGroup: 'ब्लड ग्रुप', allergies: 'एलर्जी', emergencyContact: 'आपातकालीन संपर्क', phone: 'फोन', conditions: 'मेडिकल स्थितियां', medications: 'दवाएं', encryptionKey: 'एन्क्रिप्शन कुंजी (याद रखें!)', submit: 'सेव करें', decrypt: 'डिक्रिप्ट', cancel: 'रद्द करें' },
    ta: { title: 'அவசர கார்டு', subtitle: 'ஸ்கேன் செய்யும்போது மட்டும் வெளியிடப்படும் பாதுகாப்பு மார்பு தகவல்', create: 'கார்டு உருவாக்கு', access: 'கார்டு அணுகு', bloodGroup: 'இரத்த குழு', allergies: 'அலர்ஜி', emergencyContact: 'அவசர தொடர்பு', phone: 'தொலைபேசி', conditions: 'மருத்துவ நிலைகள்', medications: 'மருத்துவங்கள்', encryptionKey: 'குறிமுறைக்கunci (நினைவில் வைக்கவும்!)', submit: 'சேமி', decrypt: 'குறிமுறையை திற', cancel: 'ரத்து' }
  };

  const t = titles.en; // Default to English for demo

  const handleCreate = async () => {
    if (!key) {
      setError('Encryption key is required');
      return;
    }

    try {
      const response = await fetch('/api/backend/emergency-cards/create', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          blood_group: cardData?.bloodGroup,
          allergies: cardData?.allergies,
          emergency_contact_name: cardData?.emergencyContact,
          emergency_contact_phone: cardData?.phone,
          medical_conditions: cardData?.conditions,
          medications: cardData?.medications,
          encryption_key: key
        })
      });

      if (!response.ok) throw new Error('Failed to create card');

      const result = await response.json();
      alert(`Emergency card created!\nToken: ${result.card_token}\n\nSave this token securely. It cannot be recovered.`);
      setShowForm(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create card');
    }
  };

  const handleAccess = async () => {
    if (!key) {
      setError('Encryption key is required');
      return;
    }

    try {
      const response = await fetch('/api/backend/emergency-cards/access', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          card_token: cardData?.card_token || '',
          encryption_key: key
        })
      });

      if (!response.ok) throw new Error('Invalid token or key');

      const data = await response.json();
      setCardData(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to access card');
    }
  };

  return (
    <div className="emergency-card" onClick={onClose}>
      <div className="emergency-card-content max-w-md" onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-bold text-text">{t.title}</h2>
          <button onClick={onClose} className="text-textMuted hover:text-text">
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <p className="text-sm text-textMuted mb-4">{t.subtitle}</p>

        {showForm ? (
          <div className="space-y-3">
            <div>
              <label className="block text-sm font-medium text-text mb-1">{t.encryptionKey}</label>
              <input
                type="password"
                value={key}
                onChange={(e) => setKey(e.target.value)}
                className="input"
                placeholder="Enter a strong key you'll remember"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-text mb-1">{t.bloodGroup}</label>
              <select
                value={cardData?.bloodGroup || ''}
                onChange={(e) => setCardData({...cardData, bloodGroup: e.target.value})}
                className="input"
              >
                <option value="">Select</option>
                <option value="A+">A+</option>
                <option value="A-">A-</option>
                <option value="B+">B+</option>
                <option value="B-">B-</option>
                <option value="AB+">AB+</option>
                <option value="AB-">AB-</option>
                <option value="O+">O+</option>
                <option value="O-">O-</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-text mb-1">{t.allergies}</label>
              <input
                type="text"
                value={cardData?.allergies || ''}
                onChange={(e) => setCardData({...cardData, allergies: e.target.value})}
                className="input"
                placeholder="e.g., Penicillin, Peanuts"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-text mb-1">{t.emergencyContact}</label>
              <input
                type="text"
                value={cardData?.emergencyContact || ''}
                onChange={(e) => setCardData({...cardData, emergencyContact: e.target.value})}
                className="input"
                placeholder="Name"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-text mb-1">{t.phone}</label>
              <input
                type="tel"
                value={cardData?.phone || ''}
                onChange={(e) => setCardData({...cardData, phone: e.target.value})}
                className="input"
                placeholder="Phone number"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-text mb-1">{t.conditions}</label>
              <textarea
                value={cardData?.conditions || ''}
                onChange={(e) => setCardData({...cardData, conditions: e.target.value})}
                className="input"
                rows={2}
                placeholder="e.g., Diabetes, Hypertension"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-text mb-1">{t.medications}</label>
              <textarea
                value={cardData?.medications || ''}
                onChange={(e) => setCardData({...cardData, medications: e.target.value})}
                className="input"
                rows={2}
                placeholder="Current medications"
              />
            </div>

            {error && <p className="text-sm text-danger">{error}</p>}

            <div className="flex gap-2">
              <button onClick={handleCreate} className="btn-primary flex-1">
                {t.create}
              </button>
              <button onClick={() => {}} className="btn-outline flex-1">
                {t.access}
              </button>
            </div>
          </div>
        ) : (
          <div className="space-y-3">
            {cardData && (
              <div className="card p-4 space-y-2">
                {Object.entries(cardData).map(([key, value]) => (
                  <div key={key} className="flex justify-between text-sm">
                    <span className="text-textMuted capitalize">{key.replace(/_/g, ' ')}:</span>
                    <span className="text-text font-medium">{String(value ?? '')}</span>
                  </div>
                ))}
              </div>
            )}
            <button onClick={() => setShowForm(true)} className="btn-ghost w-full">
              {t.cancel}
            </button>
          </div>
        )}

        <p className="text-xs text-textMuted text-center mt-4">
          Data encrypted with AES-256-GCM. Key never stored. Only you can decrypt.
        </p>
      </div>
    </div>
  );
}