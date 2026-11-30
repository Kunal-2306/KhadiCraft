// src/pages/auth/GoogleCallback.jsx
// This page lives at /auth/google/callback — it's opened inside the OAuth popup.
// It reads the access_token from the URL hash and posts it back to the opener window.

import { useEffect } from 'react';

export default function GoogleCallback() {
  useEffect(() => {
    try {
      const hash   = window.location.hash.substring(1);        // strip leading #
      const params = Object.fromEntries(new URLSearchParams(hash));
      const token  = params.access_token;

      if (token && window.opener && !window.opener.closed) {
        // Send the token back to the Login page that opened this popup
        window.opener.postMessage(
          { type: 'GOOGLE_OAUTH_TOKEN', access_token: token },
          window.location.origin
        );
      }
    } catch {
      // If anything goes wrong just close the popup
    } finally {
      window.close();
    }
  }, []);

  return (
    <div style={{
      minHeight: '100vh',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      background: '#F7F2EA',
      fontFamily: 'sans-serif',
      color: '#1B4332',
    }}>
      <div style={{ textAlign: 'center' }}>
        <div style={{ fontSize: '2rem', marginBottom: '12px' }}>⏳</div>
        <p style={{ fontSize: '0.95rem' }}>Completing sign-in…</p>
      </div>
    </div>
  );
}
