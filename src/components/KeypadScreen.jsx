import React, { useState } from 'react';

export default function KeypadScreen({ onBack, onStudentSubmit, onGoToRegister, errorMessage }) {
  const [studentId, setStudentId] = useState('');

  // Lock to 7 digits maximum
  const handleNumClick = (digit) => {
    if (studentId.length < 7) {
      setStudentId(prev => prev + digit);
    }
  };

  const handleClear = () => setStudentId('');
  const handleDelete = () => setStudentId(prev => prev.slice(0, -1));

  const isComplete = studentId.length === 7;

  return (
    <div className="keypad-split-screen">
      <div className="keypad-left-banner">
        {/* Subtle Chinese Cloud Patterns (5–8% opacity) */}
        <div className="banner-cloud-bg" aria-hidden="true" />

        <div className="banner-nav">
          <div className="logo-group">
            <span className="logo-text">MING</span>
            <span className="logo-badge">24</span>
          </div>
          <span className="student-club-tag">Student Club</span>
        </div>

        <div className="banner-food-wrapper">
          <div className="banner-food-graphic">
            <img
              src="https://images.unsplash.com/photo-1563245372-f21724e3856d?auto=format&fit=crop&w=800&q=80"
              alt="Student rewards food"
              className="banner-img"
            />
          </div>

          {/* Tiny gold sparkle accents around the food image area */}
          <div className="banner-food-sparkles" aria-hidden="true">
            <span className="banner-sparkle banner-sparkle-tr" />
            <span className="banner-sparkle banner-sparkle-bl" />
            <span className="banner-sparkle banner-sparkle-tl" />
          </div>
        </div>

        {/* Thin, elegant gold ornamental divider */}
        <div className="banner-ornamental-divider" aria-hidden="true">
          <span className="divider-line divider-line-left" />
          <span className="divider-motif">
            <svg width="28" height="14" viewBox="0 0 28 14" fill="none" xmlns="http://www.w3.org/2000/svg">
              <circle cx="3" cy="7" r="1.5" fill="#E8B962" />
              <path d="M14 1 L19 7 L14 13 L9 7 Z" fill="#E8B962" />
              <path d="M14 3.5 L17 7 L14 10.5 L11 7 Z" fill="#721419" />
              <circle cx="14" cy="7" r="1.2" fill="#F5D78E" />
              <circle cx="25" cy="7" r="1.5" fill="#E8B962" />
            </svg>
          </span>
          <span className="divider-line divider-line-right" />
        </div>

        <div className="banner-footer-text">
          <span className="member-label">MEMBERS EAT BETTER</span>
          <h2 className="banner-tagline">Tap in.<br />Stack rewards.</h2>
          <div className="reward-pill">Earn 1 point for every ₱100 spent</div>
        </div>
      </div>

      <div className="keypad-right-panel">
        <button
          id="btn-keypad-back"
          type="button"
          className="back-link"
          onClick={onBack}
        >
          ‹ Back
        </button>

        <div className="keypad-form-wrapper">
          <span className="step-tag">01 / IDENTIFY</span>
          <h2 className="identify-title">Hello there!</h2>
          <p className="identify-subtitle">
            Enter your 7-digit Student ID to check your account in the database.
          </p>

          {errorMessage && <div className="kiosk-error-alert">{errorMessage}</div>}

          <div className="student-id-display-box">
            <span className="input-label">STUDENT ID ({studentId.length}/7 DIGITS)</span>
            <div className="digits-display">
              {studentId || <span className="placeholder-digits">0000000</span>}
            </div>
          </div>

          <div className="numeric-keypad">
            {[1, 2, 3, 4, 5, 6, 7, 8, 9].map(num => (
              <button
                key={num}
                id={`btn-keypad-${num}`}
                type="button"
                className="key-btn"
                onClick={() => handleNumClick(num.toString())}
              >
                {num}
              </button>
            ))}
            <button
              id="btn-keypad-clear"
              type="button"
              className="key-btn action-key"
              onClick={handleClear}
            >
              CLR
            </button>
            <button
              id="btn-keypad-0"
              type="button"
              className="key-btn"
              onClick={() => handleNumClick('0')}
            >
              0
            </button>
            <button
              id="btn-keypad-del"
              type="button"
              className="key-btn action-key"
              onClick={handleDelete}
            >
              DEL
            </button>
          </div>

          {/* Clickable ONLY when exactly 7 digits */}
          <button
            id="btn-keypad-continue"
            type="button"
            className={`continue-btn ${isComplete ? 'active' : ''}`}
            disabled={!isComplete}
            onClick={() => {
              if (isComplete) onStudentSubmit(studentId);
            }}
          >
            {isComplete ? 'Verify & Continue →' : `Enter ${7 - studentId.length} more digits`}
          </button>

          <div className="kiosk-extra-actions">
            <button
              id="btn-keypad-register"
              type="button"
              className="register-cta-btn"
              onClick={onGoToRegister}
            >
              New to MING 24?   <strong> Register Here</strong>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}