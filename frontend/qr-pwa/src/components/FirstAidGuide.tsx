'use client';

import { useState } from 'react';

interface FirstAidGuideProps {
  language: 'en' | 'ta' | 'hi';
  onClose: () => void;
}

const firstAidSteps = {
  en: [
    { title: 'Call Emergency', steps: ['Call 108 or 112 immediately', 'Give location and details'] },
    { title: 'Check Response', steps: ['Tap and shout: "Are you okay?"', 'Check breathing'] },
    { title: 'Stop Bleeding', steps: ['Apply firm direct pressure with clean cloth', 'Do NOT remove any object stuck in wound', 'If soaked, add more cloth on top (do not remove)'] },
    { title: 'Protect Neck/Spine', steps: ['Do NOT move the person unless in immediate danger', 'Keep head and neck aligned', 'Support head manually if needed'] },
    { title: 'Recovery Position', steps: ['If unconscious but breathing', 'Roll onto side, top leg bent', 'Tilt head back to keep airway open'] },
    { title: 'Keep Warm', steps: ['Cover with blanket or clothing', 'Do NOT give food or water'] },
    { title: 'Stay With Them', steps: ['Monitor breathing until help arrives', 'Reassure them help is coming'] }
  ],
  hi: [
    { title: 'आपातकालीन कॉल करें', steps: ['तुरंत 108 या 112 पर कॉल करें', 'स्थान और विवरण दें'] },
    { title: 'प्रतिक्रिया जांचें', steps: ['थपथपाएं और चिल्लाएं: "क्या आप ठीक हैं?"', 'सांस जांचें'] },
    { title: 'खून रोकें', steps: ['साफ कपड़े से मजबूती से दबाव डालें', 'घाव में फंसी चीज न निकालें', 'अगर भीग जाए, ऊपर और कपड़ा डालें'] },
    { title: 'गर्दन/रीढ़ की रक्षा', steps: ['तत्काल खतरा न हो तो न हिलाएं', 'सिर और गर्दन सीधी रखें', 'जरूरत हो तो सिर को हाथ से सहारा दें'] },
    { title: 'रिकवरी पोजीशन', steps: ['अगर बेहोश लेकिन सांस ले रहा है', 'पक्ष की ओर लुढ़काएं, ऊपरी पैर मोड़ें', 'सिर पीछे झुकाकर वायुमार्ग खुला रखें'] },
    { title: 'गर्म रखें', steps: ['कंबल या कपड़े से ढकें', 'खाना या पानी न दें'] },
    { title: 'साथ रहें', steps: ['मदद आने तक सांस देखते रहें', 'आश्वस्त करें कि मदद आ रही है'] }
  ],
  ta: [
    { title: 'அவசர அழைப்பு', steps: ['உடனே 108 அல்லது 112 அழைக்கவும்', 'இருப்பிடம் மற்றும் விவரங்கள் கொடுங்கள்'] },
    { title: 'பதில் சரிபார்க்கவும்', steps: ['தட்டி உரக்கச் சொல்லுங்கள்: "நீங்கள் சரியா?"', 'மூச்சு சரிபார்க்கவும்'] },
    { title: 'இரத்தத்தை நிறுத்தவும்', steps: ['சுத்த துணியால் வலுவாக அழுத்தம் கொடுங்கள்', 'காயம் உள்ள பொருளை எடுக்க வேண்டாம்', 'ஒலிந்தால், மேல் இன்னொரு துணி போடுங்கள்'] },
    { title: 'கழுத்து/மேற்கு பாதுகாக்கவும்', steps: ['உடனடி ஆபத்து இல்லாவிட்டால் அசைக்க வேண்டாம்', 'தலை மற்றும் கழுத்து சரியான நிலையில் வைக்கவும்', 'தலைக்கை கையில் ஆதரிக்கவும்'] },
    { title: 'ரிகவரி நிலை', steps: ['மூर्च्छை ஆனால் மூச்சு இருந்தால்', 'பக்கமாக குழாய்விடுங்கள், மேல் காலு மோடி', 'தலை பின்ன מלחמתு மூச்சுப்பாதை திறந்து வைக்கவும்'] },
    { title: 'வெப்பமாக வைக்கவும்', steps: ['கம்பளியோ அல்லது துணியோடு மூடுங்கள்', 'ஏதையும் சாப்பிடவோ குடிக்கவோ கொடுக்க வேண்டாம்'] },
    { title: 'அவரோடு இருங்கள்', steps: ['உதவி வரும் வரை மூச்சு பாருங்கள்', 'உதவி வருகிறது என ஒப்படைக்கவும்'] }
  ]
};

export function FirstAidGuide({ language, onClose }: FirstAidGuideProps) {
  const [currentStep, setCurrentStep] = useState(0);
  const steps = firstAidSteps[language];

  const titles = {
    en: 'First Aid Guide',
    hi: 'प्राथमिक सहायता गाइड',
    ta: 'முதன்மை உதவி கையேடு'
  };

  return (
    <div className="emergency-card" onClick={onClose}>
      <div className="emergency-card-content max-w-lg max-h-[90vh] overflow-y-auto" onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-bold text-text">{titles[language]}</h2>
          <button onClick={onClose} className="text-textMuted hover:text-text">
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Progress indicator */}
        <div className="flex gap-1 mb-6 overflow-x-auto pb-2">
          {steps.map((_, i) => (
            <div
              key={i}
              className={`w-8 h-2 rounded transition-colors ${
                i < currentStep ? 'bg-success' : i === currentStep ? 'bg-primary' : 'bg-border'
              }`}
            />
          ))}
        </div>

        {/* Step content */}
        <div className="space-y-6">
          {steps.map((step, i) => (
            <div
              key={i}
              className={`fade-in ${i !== currentStep ? 'hidden' : ''}`}
            >
              <div className="flex items-start gap-4">
                <div
                  className={`step-number ${
                    i < currentStep ? 'bg-success' : i === currentStep ? 'bg-primary' : 'bg-border text-textMuted'
                  }`}
                >
                  {i + 1}
                </div>
                <div className="flex-1">
                  <h3 className="font-semibold text-text mb-2">{step.title}</h3>
                  <ul className="space-y-1 text-sm text-text">
                    {step.steps.map((s, si) => (
                      <li key={si} className="flex items-start gap-2">
                        <span className="text-primary mt-1">•</span>
                        <span>{s}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Navigation */}
        <div className="flex justify-between mt-8 pt-4 border-t border-border">
          <button
            onClick={() => setCurrentStep(Math.max(0, currentStep - 1))}
            disabled={currentStep === 0}
            className="btn-outline disabled:opacity-50"
          >
            ← Previous
          </button>
          <button
            onClick={() => setCurrentStep(Math.min(steps.length - 1, currentStep + 1))}
            disabled={currentStep === steps.length - 1}
            className="btn-primary"
          >
            {currentStep === steps.length - 1 ? 'Done' : 'Next →'}
          </button>
        </div>

        {/* Quick reference */}
        <div className="mt-6 p-3 bg-surface rounded-lg text-xs text-textMuted">
          <p className="font-medium mb-1">Quick Reference:</p>
          <p>108 / 112 • Pressure on bleeding • Don't move neck • Keep warm • Stay calm</p>
        </div>
      </div>
    </div>
  );
}