import React from 'react';

export default function HomeScreen({ onStartOrder, onOpenAdmin }) {
  return (
    <div className="home-screen">
      {/* Background Chinese Cultural Decorations */}
      <div className="home-decorations-wrapper" aria-hidden="true">
        <div className="chinese-clouds-decoration" />
        <div className="brushstroke-glow-decoration" />
        <div className="gold-sparkles-decoration" />
        <div className="chinese-waves-decoration" />
      </div>

      <header className="home-header">
        <div className="logo-group">
          <span className="logo-text">MING</span>
          <span className="logo-badge">24</span>
        </div>
        <div className="home-status">
          <button 
            id="btn-home-admin" 
            type="button" 
            className="home-admin-btn" 
            onClick={onOpenAdmin}
          >
            🔒 Staff Admin
          </button>
          <span>CHINESE KITCHEN</span>
          <span className="status-dot"></span>
          <span>OPEN 24/7</span>
        </div>
      </header>

      <main className="home-hero">
        <div className="hero-text-col">
          <p className="greeting-sub">你好 • NI HAO!</p>
          <h1 className="main-title">Good food.<br />Good mood.</h1>
          <p className="main-desc">
            Your Chinese street-food fix, made fresh and served fast. Tap in and build your perfect meal.
          </p>
          <button 
            id="btn-start-order" 
            type="button"
            className="cta-start-btn" 
            onClick={onStartOrder}
          >
            <span>Start your order</span>
            <span className="cta-arrow">→</span>
          </button>
        </div>

        {/* Photorealistic Chinese Food Collage with Subtle Moving Steam */}
        <div className="hero-food-stage">
          <div className="food-collage-container">
            {/* 1. Bamboo Steamer with Bao Buns (Upper-Middle) */}
            <div className="food-item-wrapper food-bao-steamer">
              <div className="steam-wrapper steam-bao" aria-hidden="true">
                <img 
                  src="/assets/steam/steam-2.webp" 
                  alt="" 
                  className="steam-layer steam-layer-1" 
                />
                <img 
                  src="/assets/steam/steam-2.webp" 
                  alt="" 
                  className="steam-layer steam-layer-2" 
                />
              </div>
              <img
                src="/assets/food/bao-steamer.webp"
                alt="Fluffy Steamed Chinese Bao Buns in Bamboo Steamer"
                className="food-photo"
                loading="eager"
              />
            </div>

            {/* 2. Stir-Fried Noodles Bowl (Upper-Right) */}
            <div className="food-item-wrapper food-noodles">
              <div className="steam-wrapper steam-noodles" aria-hidden="true">
                <img 
                  src="/assets/steam/steam-1.webp" 
                  alt="" 
                  className="steam-layer steam-layer-1" 
                />
                <img 
                  src="/assets/steam/steam-1.webp" 
                  alt="" 
                  className="steam-layer steam-layer-2" 
                />
              </div>
              <img
                src="/assets/food/noodles.webp"
                alt="Glossy Chinese Stir-Fried Chow Mein Noodles"
                className="food-photo"
                loading="eager"
              />
            </div>

            {/* 3. Crispy Golden Spring Rolls (Middle) */}
            <div className="food-item-wrapper food-spring-rolls">
              <img
                src="/assets/food/spring-rolls.webp"
                alt="Golden Crispy Chinese Spring Rolls"
                className="food-photo"
                loading="eager"
              />
            </div>

            {/* 4. Dumplings Plate (Lower-Middle) */}
            <div className="food-item-wrapper food-dumplings">
              <div className="steam-wrapper steam-dumplings" aria-hidden="true">
                <img 
                  src="/assets/steam/steam-3.webp" 
                  alt="" 
                  className="steam-layer steam-layer-1" 
                />
                <img 
                  src="/assets/steam/steam-3.webp" 
                  alt="" 
                  className="steam-layer steam-layer-2" 
                />
              </div>
              <img
                src="/assets/food/dumplings.webp"
                alt="Pan-Seared and Steamed Chinese Dumplings"
                className="food-photo"
                loading="eager"
              />
            </div>

            {/* 5. Chinese Fried Rice Bowl (Lower-Right) */}
            <div className="food-item-wrapper food-fried-rice">
              <img
                src="/assets/food/fried-rice.webp"
                alt="Wok-Tossed Savory Chinese Fried Rice"
                className="food-photo"
                loading="eager"
              />
            </div>
          </div>
        </div>
      </main>

      <footer className="home-ticker">
        <span>DIM SUM</span> <span>•</span>
        <span>CHOW MEIN</span> <span>•</span>
        <span>XIAOLONGBAO</span> <span>•</span>
        <span>NOODLES</span>
      </footer>
    </div>
  );
}
