'use client';

import { Suspense, useEffect, useState, useRef } from 'react';
import { useSearchParams } from 'next/navigation';
import { EmergencyResponse } from '@/components/EmergencyResponse';
import { LanguageSelector } from '@/components/LanguageSelector';
import { OfflineBanner } from '@/components/OfflineBanner';
import { FirstAidGuide } from '@/components/FirstAidGuide';
import { EmergencyCardModal } from '@/components/EmergencyCardModal';

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? '';
const CORRIDOR_ID = 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11';

function QRPageContent() {
  const searchParams = useSearchParams();
  const [language, setLanguage] = useState<'en' | 'ta' | 'hi'>('en');
  const [dispatchData, setDispatchData] = useState<any>(null);
  const [showFirstAid, setShowFirstAid] = useState(false);
  const [showEmergencyCard, setShowEmergencyCard] = useState(false);
  const [offline, setOffline] = useState(false);
  const [cachedData, setCachedData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Get location from URL params or GPS
  const urlLat = searchParams.get('lat');
  const urlLon = searchParams.get('lon');
  const urlLang = searchParams.get('lang');
  const cardToken = searchParams.get('card');

  useEffect(() => {
    if (urlLang) {
      setLanguage(urlLang as 'en' | 'ta' | 'hi');
    }
  }, [urlLang]);

  useEffect(() => {
    // Check online status
    const handleOnline = () => setOffline(false);
    const handleOffline = () => setOffline(true);
    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);
    setOffline(!navigator.onLine);
    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);

  // Load cached data for offline use
  useEffect(() => {
    const loadCache = async () => {
      try {
        const cache = await caches.open('golden-hour-grid-v1');
        const response = await cache.match('/api/cached-data');
        if (response) {
          const data = await response.json();
          setCachedData(data);
        }
      } catch (e) {
        console.log('No cache available');
      }
    };
    loadCache();
  }, []);

  const getLocation = (): Promise<{ lat: number; lon: number; accuracy?: number }> => {
    return new Promise((resolve, reject) => {
      if (urlLat && urlLon) {
        resolve({
          lat: parseFloat(urlLat),
          lon: parseFloat(urlLon),
          accuracy: 10
        });
        return;
      }

      if (!navigator.geolocation) {
        reject(new Error('Geolocation not supported'));
        return;
      }

      navigator.geolocation.getCurrentPosition(
        (pos) => resolve({
          lat: pos.coords.latitude,
          lon: pos.coords.longitude,
          accuracy: pos.coords.accuracy
        }),
        (err) => reject(err),
        { enableHighAccuracy: true, timeout: 10000, maximumAge: 30000 }
      );
    });
  };

  const handleDispatch = async () => {
    setLoading(true);
    setError(null);

    try {
      const location = await getLocation();

      const response = await fetch(`${API_URL}/api/v1/dispatch`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          corridor_id: CORRIDOR_ID,
          latitude: location.lat,
          longitude: location.lon,
          language,
          location_accuracy_meters: location.accuracy,
          location_source: urlLat ? 'qr_param' : 'gps',
          channel: 'qr'
        })
      });

      if (!response.ok) throw new Error('Dispatch failed');

      const data = await response.json();
      setDispatchData(data);

      // Log the scan
      await fetch(`${API_URL}/api/v1/scan-logs`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          corridor_id: CORRIDOR_ID,
          channel: 'qr',
          latitude: location.lat,
          longitude: location.lon,
          location_accuracy_meters: location.accuracy,
          location_source: urlLat ? 'qr_param' : 'gps',
          language,
          emergency_card_accessed: false
        })
      });

    } catch (err) {
      // Try offline cached response
      if (cachedData && offline) {
        setDispatchData(cachedData);
        setError('Using cached data (offline mode)');
      } else {
        setError(err instanceof Error ? err.message : 'Failed to get emergency info');
      }
    } finally {
      setLoading(false);
    }
  };

  // Auto-dispatch on load if location is available
  useEffect(() => {
    handleDispatch();
  }, [urlLat, urlLon, language]);

  const texts = {
    en: {
      title: 'Golden Hour Grid',
      subtitle: 'Emergency Response for NH-32',
      loading: 'Finding nearest trauma care...',
      error: 'Could not get emergency info. Try again or call 108/112 directly.',
      hospital: 'Nearest Trauma Hospital',
      firstAid: 'Nearest First-Aid Node',
      ambulanceETA: 'Est. Ambulance Arrival',
      hospitalETA: 'Est. Hospital Arrival',
      callEmergency: 'Call Emergency',
      firstAidSteps: 'First Aid Steps',
      goodSamaritan: 'Good Samaritan Protection',
      cashlessScheme: 'Cashless Crash Treatment',
      offlineMode: 'Offline Mode - Using Cached Data',
      scanQR: 'Scan QR for Emergency Help',
      poweredBy: 'PanIIT x CoERS IIT Madras 2027'
    },
    hi: {
      title: 'गोल्डन आवर ग्रिड',
      subtitle: 'NH-32 के लिए आपातकालीन प्रतिक्रिया',
      loading: 'निकटतम ट्रॉमा देखभाल ढूंढ रहे हैं...',
      error: 'आपातकालीन जानकारी नहीं मिल सकी। फिर से कोशिश करें या सीधे 108/112 पर कॉल करें।',
      hospital: 'निकटतम ट्रॉमा अस्पताल',
      firstAid: 'निकटतम प्राथमिक सहायता केंद्र',
      ambulanceETA: 'अनुमानित एम्बुलेंस आगमन',
      hospitalETA: 'अनुमानित अस्पताल आगमन',
      callEmergency: 'आपातकालीन कॉल',
      firstAidSteps: 'प्राथमिक सहायता चरण',
      goodSamaritan: 'गुड समरिटन सुरक्षा',
      cashlessScheme: 'कैशलेस क्रैश उपचार',
      offlineMode: 'ऑफ़लाइन मोड - कैश्ड डेटा का उपयोग',
      scanQR: 'आपातकालीन सहायता के लिए QR स्कैन करें',
      poweredBy: 'PanIIT x CoERS IIT मद्रास 2027'
    },
    ta: {
      title: 'கோல்டன் ஆவர் அலகு',
      subtitle: 'NH-32ற்கான அவசர பதில்',
      loading: 'அருகிலுள்ள ட்ராமா பராமரிப்பை தேடுகிறது...',
      error: 'அவசர தகவல் பெற முடியவில்லை. மீண்டும் முயற்சிக்கவும் அல்லது 108/112 atacar நേരில் அழைக்கவும்.',
      hospital: 'அருகிலுள்ள ட்ராமா மருத்துவமனை',
      firstAid: 'அருகிலுள்ள முதன்மை உதவி மையம்',
      ambulanceETA: 'அனுமானிக்கப்பட்ட அம்புலன்ஸ் வருகை',
      hospitalETA: 'அனுமானிக்கப்பட்ட மருத்துவமனை வருகை',
      callEmergency: 'அவசர அழைப்பு',
      firstAidSteps: 'முதன்மை உதவி படிகள்',
      goodSamaritan: 'நல்ல சமரித்தான் பாதுகாப்பு',
      cashlessScheme: 'பணமில்லாத விபத்து சிகிச்சை',
      offlineMode: 'ஆஃப்லைன் முறை - கேஷ்டு தரவு பயன்படுத்தப்படுகிறது',
      scanQR: 'அவசர உதவிக்கு QR ஸ்கാൻ செய்யவும்',
      poweredBy: 'PanIIT x CoERS IIT மெட்ராஸ் 2027'
    }
  };

  const t = texts[language];

  return (
    <div className="min-h-screen bg-background flex flex-col">
      {offline && (
        <OfflineBanner text={t.offlineMode} />
      )}

      <header className="bg-primary text-white p-4">
        <div className="max-w-md mx-auto text-center">
          <h1 className="text-xl font-bold">{t.title}</h1>
          <p className="text-sm opacity-90">{t.subtitle}</p>
        </div>
      </header>

      <main className="flex-1 max-w-md mx-auto w-full p-4 space-y-4">
        <LanguageSelector
          currentLanguage={language}
          onChange={setLanguage}
        />

        {loading && (
          <div className="card p-8 text-center">
            <div className="spinner w-10 h-10 mx-auto mb-4"></div>
            <p className="text-textMuted">{t.loading}</p>
          </div>
        )}

        {error && !dispatchData && (
          <div className="card p-6 border-l-4 border-danger">
            <p className="text-danger font-medium mb-2">⚠️ Error</p>
            <p className="text-textMuted">{error}</p>
            <button
              onClick={handleDispatch}
              className="btn-primary mt-4 w-full"
            >
              Retry
            </button>
          </div>
        )}

        {dispatchData && (
          <EmergencyResponse
            data={dispatchData}
            texts={t}
            language={language}
            onFirstAidClick={() => setShowFirstAid(true)}
            onEmergencyCardClick={() => setShowEmergencyCard(true)}
          />
        )}

        {!loading && !dispatchData && !error && (
          <div className="card p-8 text-center">
            <div className="text-6xl mb-4">📱</div>
            <h2 className="text-lg font-semibold text-text mb-2">{t.scanQR}</h2>
            <p className="text-textMuted mb-4">
              This page finds the nearest trauma hospital and first-aid node
              for NH-32 Chennai–Trichy corridor.
            </p>
            <button
              onClick={handleDispatch}
              className="btn-primary"
            >
              Get Emergency Help
            </button>
          </div>
        )}

        <div className="card p-4 bg-surface text-center text-xs text-textMuted">
          <p>{t.poweredBy}</p>
          <p className="mt-1">Theme 3: Emergency Care that Saves Crash Victims</p>
        </div>
      </main>

      {showFirstAid && (
        <FirstAidGuide
          language={language}
          onClose={() => setShowFirstAid(false)}
        />
      )}

      {showEmergencyCard && (
        <EmergencyCardModal
          onClose={() => setShowEmergencyCard(false)}
        />
      )}
    </div>
  );
}

export default function QRPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen flex items-center justify-center bg-background">
          <div className="spinner w-10 h-10" />
        </div>
      }
    >
      <QRPageContent />
    </Suspense>
  );
}