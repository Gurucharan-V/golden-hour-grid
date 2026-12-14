'use client';

interface LanguageSelectorProps {
  currentLanguage: 'en' | 'ta' | 'hi';
  onChange: (lang: 'en' | 'ta' | 'hi') => void;
}

const languages = [
  { code: 'en' as const, name: 'English', nativeName: 'English' },
  { code: 'hi' as const, name: 'हिंदी', nativeName: 'Hindi' },
  { code: 'ta' as const, name: 'தமிழ்', nativeName: 'Tamil' }
];

export function LanguageSelector({ currentLanguage, onChange }: LanguageSelectorProps) {
  return (
    <div className="card p-3">
      <div className="flex items-center justify-between mb-2">
        <span className="text-sm font-medium text-text">Language / भाषा / மொழி</span>
      </div>
      <div className="flex gap-2 overflow-x-auto pb-2">
        {languages.map((lang) => (
          <button
            key={lang.code}
            onClick={() => onChange(lang.code)}
            className={`language-pill whitespace-nowrap ${
              currentLanguage === lang.code
                ? 'language-pill-active'
                : 'language-pill-inactive'
            }`}
            aria-pressed={currentLanguage === lang.code}
          >
            {lang.nativeName}
          </button>
        ))}
      </div>
    </div>
  );
}