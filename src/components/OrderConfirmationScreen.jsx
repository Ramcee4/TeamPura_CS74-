import React, { useState } from 'react';

export default function OrderConfirmationScreen({ orderResult, onEndSession, onOrderMore, onStudentUpdate }) {
  const [studentData, setStudentData] = useState(
    orderResult?.updatedStudent || orderResult?.student || null
  );
  const [currentPoints, setCurrentPoints] = useState(
    orderResult?.updatedStudent?.points ?? orderResult?.student?.points ?? 58
  );
  const [redeemModal, setRedeemModal] = useState(null);
  const [showReceipt, setShowReceipt] = useState(false);
  const [isRedeeming, setIsRedeeming] = useState(false);

  const studentId = String(studentData?.id || '');
  const studentName = studentData?.name || 'STUDENT MEMBER';

  const formattedId = studentId.length === 7
    ? `${studentId.slice(0, 3)} • • ${studentId.slice(-3)}`
    : studentId || 'GUEST';

  // Receipt Details
  const orderNum = orderResult?.orderId || '1042';
  const orderItems = orderResult?.items || [];
  const diningOption = orderResult?.diningOption === 'take-out' ? 'TAKE OUT' : 'DINE IN';
  const paymentMethod = orderResult?.paymentMethod?.toUpperCase() || 'CASH';
  const timestamp = orderResult?.timestamp || new Date().toLocaleString();
  const subtotal = orderResult?.subtotal ?? (orderResult?.total ? orderResult.total / 1.05 : 0);
  const serviceFee = orderResult?.serviceFee ?? (orderResult?.total ? orderResult.total - subtotal : 0);
  const grandTotal = orderResult?.total ?? 0;

  const treatsList = [
    {
      id: 'milktea',
      title: 'Free Pearl Milk Tea',
      desc: 'Choice of classic or brown sugar',
      cost: 50,
      icon: '🧋',
      btnId: 'btn-redeem-milktea'
    },
    {
      id: 'dumplings',
      title: 'Free Crystal Shrimp Dumplings',
      desc: 'Valid on your next order',
      cost: 300,
      icon: '🥟',
      btnId: 'btn-redeem-dumplings'
    },
    {
      id: 'discount',
      title: '₱100 off your meal',
      desc: 'Minimum order of ₱1,000',
      cost: 500,
      icon: '🎫',
      btnId: 'btn-redeem-discount'
    },
    {
      id: 'noodles',
      title: 'Free Specialty Noodles',
      desc: 'Any bowl, any day',
      cost: 800,
      icon: '🍜',
      btnId: 'btn-redeem-noodles'
    }
  ];

  const handleRedeem = async (treat) => {
    if (!studentData?.id || studentData.id === 'GUEST') {
      setRedeemModal({
        success: false,
        title: 'Member Only',
        message: 'Guest orders cannot redeem points. Please register your student ID to earn and spend rewards!'
      });
      return;
    }

    if (currentPoints < treat.cost) {
      const diff = treat.cost - currentPoints;
      setRedeemModal({
        success: false,
        title: 'Not Enough Points',
        message: `You have ${currentPoints} PTS. You need ${diff} more points to redeem "${treat.title}".`
      });
      return;
    }

    setIsRedeeming(true);
    try {
      const res = await fetch('http://localhost:5000/api/treats/redeem', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          student_id: studentData.id,
          treat_title: treat.title,
          points_cost: treat.cost
        })
      });

      if (!res.ok) {
        let errMsg = 'Please restart "node server.js" in your terminal to enable redemption.';
        try {
          const errData = await res.json();
          if (errData.error) errMsg = errData.error;
        } catch {}
        setRedeemModal({
          success: false,
          title: 'Redemption Failed',
          message: errMsg
        });
        setIsRedeeming(false);
        return;
      }

      const data = await res.json();
      if (data.success) {
        const updated = data.updatedStudent || data.student;
        setStudentData(updated);
        setCurrentPoints(updated.points);
        if (onStudentUpdate) onStudentUpdate(updated);

        setRedeemModal({
          success: true,
          title: '🎉 Treat Redeemed!',
          message: `You successfully redeemed "${treat.title}" for ${treat.cost} PTS! Please claim it at the counter.`
        });
      }
    } catch {
      setRedeemModal({
        success: false,
        title: 'Server Error',
        message: 'Could not connect to database server. Please ensure "node server.js" is running.'
      });
    }
    setIsRedeeming(false);
  };

  return (
    <div className="confirmation-page-container">
      {/* Top Banner */}
      <section className="confirmation-banner">
        <header className="banner-top-header">
          <div className="logo-group">
            <span className="logo-text">MING</span>
            <span className="logo-badge">24</span>
          </div>
          <div className="confirmation-top-actions">
            <button 
              id="btn-view-receipt" 
              type="button" 
              className="view-receipt-btn" 
              onClick={() => setShowReceipt(true)}
            >
              📄 View Receipt
            </button>
            <button id="btn-end-session" type="button" className="end-session-btn" onClick={onEndSession}>
              End session
            </button>
          </div>
        </header>

        <div className="banner-hero-grid">
          <div className="banner-left-text">
            <div className="success-status-pill">
              <span>✓ Payment successful</span>
            </div>
            <span className="student-club-tag">MING 24 STUDENT CLUB</span>
            <h1 className="banner-main-title">
              Your good food goes<br />further
            </h1>
            <p className="banner-sub-desc">
              Eat, earn, and unlock something delicious everytime you visit.
            </p>
          </div>

          <div className="digital-student-card">
            <div className="card-top">
              <span className="card-label">ACCUMULATED REWARD POINTS</span>
              <span className="card-chip-icon">★</span>
            </div>
            <div className="card-balance">
              {currentPoints} <span className="card-pts-label">PTS</span>
            </div>
            <div className="card-bottom">
              <span>{studentName.toUpperCase()}</span>
              <span className="masked-id">{formattedId}</span>
            </div>
          </div>
        </div>
      </section>

      {/* Rewards Progress Dashboard */}
      <section className="confirmation-dashboard">
        <div className="dashboard-grid">
          <div className="dash-card rewards-card">
            <span className="dash-card-label">YOUR REWARDS</span>
            <div className="points-display">
              <span className="points-number">{currentPoints}</span>
              <span className="points-unit">PTS</span>
            </div>
            <p className="points-sub-info">
              {currentPoints >= 500
                ? 'You have unlocked free meals!'
                : `${500 - currentPoints} more points for your next free meal.`}
            </p>

            <div className="progress-bar-wrap">
              <div 
                className="progress-bar-fill" 
                style={{ width: `${Math.min(100, (currentPoints / 500) * 100)}%` }}
              ></div>
            </div>
            <div className="progress-bar-labels">
              <span>0</span>
              <span className="active-mark">{currentPoints}</span>
              <span>500</span>
            </div>

            <div className="rewards-stats-row">
              <div className="stat-col">
                <span className="stat-name">Orders</span>
                <span className="stat-value">{studentData?.orders_count || 1}</span>
              </div>
              <div className="stat-col">
                <span className="stat-name">Points Earned Today</span>
                <span className="stat-value">+{orderResult?.pointsEarned || 0}</span>
              </div>
              <div className="stat-col">
                <span className="stat-name">Member tier</span>
                <span className="stat-value">{studentData?.member_tier || 'Silver'}</span>
              </div>
            </div>
          </div>

          {/* Treat Redemptions */}
          <div className="dash-card treats-card">
            <div className="treats-header">
              <div>
                <span className="dash-card-label">SPEND YOUR POINTS</span>
                <h3 className="treats-title">Choose a treat</h3>
              </div>
              <span className="available-count">{treatsList.length} AVAILABLE</span>
            </div>

            <div className="treats-list">
              {treatsList.map(treat => {
                const canAfford = currentPoints >= treat.cost;
                return (
                  <div key={treat.id} className="treat-row">
                    <div className="treat-icon-box">{treat.icon}</div>
                    <div className="treat-info">
                      <h4>{treat.title}</h4>
                      <p>{treat.desc}</p>
                    </div>
                    <div className="treat-action">
                      <span className="treat-cost">{treat.cost} PTS</span>
                      <button
                        id={treat.btnId}
                        type="button"
                        className={`redeem-btn ${canAfford ? 'can-redeem' : ''}`}
                        onClick={() => handleRedeem(treat)}
                        disabled={isRedeeming}
                      >
                        Redeem
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </section>

      {/* Footer Navigation */}
      <footer className="confirmation-footer-bar">
        <p className="footer-status-text">Your order is confirmed and sent to the kitchen.</p>
        <div className="confirmation-footer-btns">
          <button 
            id="btn-footer-receipt" 
            type="button" 
            className="secondary-receipt-btn" 
            onClick={() => setShowReceipt(true)}
          >
            📄 View Receipt
          </button>
          <button id="btn-order-more" type="button" className="order-more-btn" onClick={onOrderMore}>
            Order more →
          </button>
        </div>
      </footer>

      {/* Treat Modal */}
      {redeemModal && (
        <div className="custom-modal-overlay">
          <div className="custom-modal-card">
            <div className={`modal-icon-badge ${redeemModal.success ? '' : 'warning'}`}>
              {redeemModal.success ? '🎁' : '⚠️'}
            </div>
            <h3 className="custom-modal-title">{redeemModal.title}</h3>
            <p className="custom-modal-sub">{redeemModal.message}</p>
            <div className="modal-actions-row">
              <button
                id="btn-modal-redeem-close"
                type="button"
                className="modal-primary-btn"
                onClick={() => setRedeemModal(null)}
              >
                Got it
              </button>
            </div>
          </div>
        </div>
      )}

      {/* 📄 Thermal Paper Receipt Modal */}
      {showReceipt && (
        <div className="custom-modal-overlay">
          <div className="receipt-modal-container">
            <div className="receipt-paper">
              <div className="receipt-header">
                <h2 className="receipt-brand-title">MING 24</h2>
                <p className="receipt-brand-sub">CHINESE KITCHEN • OPEN 24/7</p>
                <p className="receipt-branch">Kiosk #01 • Self-Service Terminal</p>
                <div className="receipt-divider-dash"></div>
                
                <div className="receipt-order-tag">
                  <span className="receipt-dining-type">{diningOption}</span>
                  <span className="receipt-order-id">ORDER #{orderNum}</span>
                </div>
                
                <div className="receipt-meta-grid">
                  <span>DATE: {timestamp}</span>
                  <span>MEMBER: {studentName.toUpperCase()}</span>
                  <span>STUDENT ID: {formattedId}</span>
                </div>
              </div>

              <div className="receipt-divider-dash"></div>

              {/* Items Section */}
              <div className="receipt-items-section">
                <div className="receipt-table-header">
                  <span>QTY / ITEM</span>
                  <span>AMOUNT</span>
                </div>
                <div className="receipt-divider-dotted"></div>
                {orderItems.length === 0 ? (
                  <div className="receipt-item-row">
                    <span>1x Order Items</span>
                    <span>₱{Number(grandTotal).toFixed(2)}</span>
                  </div>
                ) : (
                  orderItems.map(item => (
                    <div key={item.id} className="receipt-item-row">
                      <div className="receipt-item-info">
                        <strong>{item.qty}x {item.name}</strong>
                        {item.chinese_name && <small>{item.chinese_name}</small>}
                      </div>
                      <span className="receipt-item-price">
                        ₱{(item.price * item.qty).toFixed(2)}
                      </span>
                    </div>
                  ))
                )}
              </div>

              <div className="receipt-divider-dash"></div>

              {/* Totals Section */}
              <div className="receipt-totals-section">
                <div className="receipt-totals-row">
                  <span>Subtotal:</span>
                  <span>₱{Number(subtotal).toFixed(2)}</span>
                </div>
                <div className="receipt-totals-row">
                  <span>Service Fee (5%):</span>
                  <span>₱{Number(serviceFee).toFixed(2)}</span>
                </div>
                <div className="receipt-totals-row grand-total-row">
                  <strong>TOTAL PAID:</strong>
                  <strong>₱{Number(grandTotal).toFixed(2)}</strong>
                </div>
                <div className="receipt-totals-row payment-method-row">
                  <span>Payment Method:</span>
                  <span className="method-badge-text">{paymentMethod}</span>
                </div>
              </div>

              <div className="receipt-divider-dash"></div>

              {/* Points Summary */}
              <div className="receipt-points-section">
                <div className="receipt-points-row">
                  <span>★ Points Earned Today:</span>
                  <strong>+{orderResult?.pointsEarned || 0} PTS</strong>
                </div>
                <div className="receipt-points-row">
                  <span>★ Accumulated Balance:</span>
                  <strong>{currentPoints} PTS</strong>
                </div>
              </div>

              <div className="receipt-divider-dash"></div>

              {/* Barcode & Notice */}
              <div className="receipt-barcode-footer">
                <div className="simulated-barcode">
                  ||| | |||| | ||| |||| | || ||||| ||| | |||
                </div>
                <p className="receipt-claim-notice">
                  Please wait for your order number to be called on the counter screen.
                </p>
                <p className="receipt-thank-you">THANK YOU FOR DINING WITH US!</p>
              </div>
            </div>

            {/* Receipt Modal Actions */}
            <div className="receipt-modal-actions">
              <button 
                id="btn-print-receipt" 
                type="button" 
                className="receipt-print-btn" 
                onClick={() => window.print()}
              >
                🖨️ Print Receipt
              </button>
              <button 
                id="btn-close-receipt" 
                type="button" 
                className="receipt-close-btn" 
                onClick={() => setShowReceipt(false)}
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}