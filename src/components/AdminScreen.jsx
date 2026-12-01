import React, { useState, useEffect } from 'react';

export default function AdminScreen({ menuItems, onBackToKiosk, onMenuItemAdded, onMenuItemDeleted }) {
  const [activeTab, setActiveTab] = useState('menu'); // 'menu' | 'topups'
  const [formData, setFormData] = useState({
    name: '',
    chinese_name: '',
    category: 'Dim Sum & Bao',
    price: '',
    description: '',
    image: '',
    tag: 'NEW'
  });
  const [previewImage, setPreviewImage] = useState('');
  const [statusMsg, setStatusMsg] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [itemToDelete, setItemToDelete] = useState(null);
  const [showExitModal, setShowExitModal] = useState(false);

  // Top-Up Requests State
  const [topupRequests, setTopupRequests] = useState([]);
  const [topupAction, setTopupAction] = useState(null); // { req, action: 'approve' | 'decline' }
  const [topupStatusMsg, setTopupStatusMsg] = useState('');
  const [isProcessingTopup, setIsProcessingTopup] = useState(false);

  const categories = ['Dim Sum & Bao', 'Rice & Wok', 'Quick Bites', 'Drinks & Desserts'];

  const fetchTopUpRequests = async () => {
    try {
      const res = await fetch('http://localhost:5000/api/topups');
      if (res.ok) {
        const data = await res.json();
        setTopupRequests(data);
      }
    } catch {
      // Ignore silent fetch error
    }
  };

  useEffect(() => {
    fetchTopUpRequests();
    const interval = setInterval(fetchTopUpRequests, 5000);
    return () => clearInterval(interval);
  }, []);

  const pendingCount = topupRequests.filter(r => r.status === 'pending').length;

  const handleChange = (e) => {
    setFormData(prev => ({
      ...prev,
      [e.target.name]: e.target.value
    }));
  };

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      const reader = new FileReader();
      reader.onloadend = () => {
        setFormData(prev => ({ ...prev, image: reader.result }));
        setPreviewImage(reader.result);
      };
      reader.readAsDataURL(file);
    }
  };

  const handleAddItem = async (e) => {
    e.preventDefault();
    if (!formData.name.trim() || !formData.price) {
      setStatusMsg('Please provide product name and price.');
      return;
    }

    setIsSubmitting(true);
    try {
      const res = await fetch('http://localhost:5000/api/menu', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData)
      });
      const data = await res.json();

      if (data.success) {
        onMenuItemAdded(data.item);
        setStatusMsg(`✓ "${data.item.name}" successfully added to SQLite!`);
        setFormData({
          name: '',
          chinese_name: '',
          category: 'Dim Sum & Bao',
          price: '',
          description: '',
          image: '',
          tag: 'NEW'
        });
        setPreviewImage('');
      }
    } catch {
      setStatusMsg('Error connecting to backend server.');
    }
    setIsSubmitting(false);
  };

  const confirmDeleteAction = async () => {
    if (!itemToDelete) return;
    try {
      await fetch(`http://localhost:5000/api/menu/${itemToDelete.id}`, { method: 'DELETE' });
      onMenuItemDeleted(itemToDelete.id);
      setStatusMsg(`✓ "${itemToDelete.name}" deleted from SQLite.`);
      setItemToDelete(null);
    } catch {
      setStatusMsg('Failed to delete item from server.');
      setItemToDelete(null);
    }
  };

  const confirmTopUpAction = async () => {
    if (!topupAction) return;
    const { req, action } = topupAction;
    setIsProcessingTopup(true);
    try {
      const res = await fetch(`http://localhost:5000/api/topups/${req.id}/${action}`, {
        method: 'POST'
      });
      const data = await res.json();

      if (res.ok && data.success) {
        setTopupRequests(prev =>
          prev.map(item => (item.id === req.id ? data.updatedRequest : item))
        );
        setTopupStatusMsg(
          action === 'approve'
            ? `✓ Approved ₱${Number(req.amount).toFixed(2)} top-up for ${req.student_name}!`
            : `✕ Declined ₱${Number(req.amount).toFixed(2)} top-up request from ${req.student_name}.`
        );
      } else {
        setTopupStatusMsg(data.error || 'Could not process top-up request.');
      }
    } catch {
      setTopupStatusMsg('Error connecting to backend server.');
    }
    setIsProcessingTopup(false);
    setTopupAction(null);
  };

  return (
    <div className="admin-page-container">
      {/* Admin Top Navigation */}
      <header className="admin-header">
        <div className="admin-brand">
          <span className="logo-text">MING</span>
          <span className="logo-badge">24</span>
          <span className="admin-badge">ADMIN PORTAL</span>
        </div>

        <div className="admin-tabs-bar">
          <button
            id="btn-admin-tab-menu"
            type="button"
            className={`admin-tab-btn ${activeTab === 'menu' ? 'active' : ''}`}
            onClick={() => setActiveTab('menu')}
          >
            🍜 Menu Products
          </button>
          <button
            id="btn-admin-tab-topups"
            type="button"
            className={`admin-tab-btn ${activeTab === 'topups' ? 'active' : ''}`}
            onClick={() => {
              setActiveTab('topups');
              fetchTopUpRequests();
            }}
          >
            💳 Top-Up Requests
            {pendingCount > 0 && <span className="pending-count-pill">{pendingCount}</span>}
          </button>
        </div>

        <button
          id="btn-admin-back"
          type="button"
          className="admin-exit-btn"
          onClick={() => setShowExitModal(true)}
        >
          Exit to Kiosk →
        </button>
      </header>

      {/* TAB 1: MENU MANAGEMENT */}
      {activeTab === 'menu' && (
        <main className="admin-main-grid">
          <section className="admin-form-card">
            <h2 className="admin-section-title">Add New Product</h2>
            <p className="admin-section-sub">Upload dish photos directly from your computer.</p>

            {statusMsg && <div className="admin-status-alert">{statusMsg}</div>}

            <form onSubmit={handleAddItem} className="admin-add-form">
              <div className="admin-field-row">
                <div className="admin-field">
                  <label>PRODUCT NAME (ENGLISH) *</label>
                  <input
                    id="input-admin-name"
                    type="text"
                    name="name"
                    value={formData.name}
                    onChange={handleChange}
                    required
                  />
                </div>
                <div className="admin-field">
                  <label>CHINESE NAME</label>
                  <input
                    id="input-admin-chinese-name"
                    type="text"
                    name="chinese_name"
                    value={formData.chinese_name}
                    onChange={handleChange}
                  />
                </div>
              </div>

              <div className="admin-field-row">
                <div className="admin-field">
                  <label>CATEGORY *</label>
                  <select
                    id="select-admin-category"
                    name="category"
                    value={formData.category}
                    onChange={handleChange}
                  >
                    {categories.map(cat => (
                      <option key={cat} value={cat}>{cat}</option>
                    ))}
                  </select>
                </div>
                <div className="admin-field">
                  <label>PRICE (₱ PHP) *</label>
                  <input
                    id="input-admin-price"
                    type="number"
                    name="price"
                    step="0.01"
                    value={formData.price}
                    onChange={handleChange}
                    required
                  />
                </div>
              </div>

              <div className="admin-field">
                <label>DESCRIPTION</label>
                <textarea
                  id="input-admin-description"
                  name="description"
                  rows="2"
                  value={formData.description}
                  onChange={handleChange}
                />
              </div>

              <div className="admin-field">
                <label>UPLOAD PHOTO FROM YOUR COMPUTER</label>
                <input
                  id="input-admin-file-upload"
                  type="file"
                  accept="image/*"
                  onChange={handleFileChange}
                  className="admin-file-input"
                />
                {previewImage && (
                  <div className="upload-preview-box">
                    <img src={previewImage} alt="Preview" className="upload-preview-thumb" />
                    <span>✓ Photo selected and ready to save</span>
                  </div>
                )}
              </div>

              <div className="admin-field">
                <label>BADGE / TAG</label>
                <select
                  id="select-admin-tag"
                  name="tag"
                  value={formData.tag}
                  onChange={handleChange}
                >
                  <option value="">No Badge</option>
                  <option value="NEW">NEW</option>
                  <option value="BEST SELLER">BEST SELLER</option>
                  <option value="POPULAR">POPULAR</option>
                  <option value="CHEF PICK">CHEF PICK</option>
                </select>
              </div>

              <button
                id="btn-admin-submit-item"
                type="submit"
                className="admin-submit-btn"
                disabled={isSubmitting}
              >
                {isSubmitting ? 'Saving to SQLite...' : '+ Add Item to Menu'}
              </button>
            </form>
          </section>

          <section className="admin-list-card">
            <div className="admin-list-header">
              <h2 className="admin-section-title">Current Menu Items</h2>
              <span className="items-count-badge">{menuItems.length} Products in SQLite</span>
            </div>

            <div className="admin-items-table-wrap">
              <table className="admin-table">
                <thead>
                  <tr>
                    <th>Dish</th>
                    <th>Category</th>
                    <th>Price</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {menuItems.map(item => (
                    <tr key={item.id}>
                      <td>
                        <div className="table-dish-cell">
                          <img src={item.image} alt={item.name} className="table-dish-thumb" />
                          <div>
                            <strong>{item.name}</strong>
                            <span className="table-dish-cn">{item.chinese_name}</span>
                          </div>
                        </div>
                      </td>
                      <td>{item.category}</td>
                      <td><strong>₱{Number(item.price).toFixed(2)}</strong></td>
                      <td>
                        <button
                          id={`btn-admin-delete-${item.id}`}
                          type="button"
                          className="admin-delete-btn"
                          onClick={() => setItemToDelete(item)}
                        >
                          Delete
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </main>
      )}

      {/* TAB 2: TOP-UP REQUESTS */}
      {activeTab === 'topups' && (
        <main className="admin-topups-container">
          <section className="admin-list-card">
            <div className="admin-list-header">
              <div>
                <h2 className="admin-section-title">Student Balance Top-Up Requests</h2>
                <p className="admin-section-sub">
                  Approve or decline student top-up requests before their balance is credited.
                </p>
              </div>
              <div className="admin-topup-header-right">
                <span className="items-count-badge">{pendingCount} Pending</span>
                <button
                  id="btn-admin-topup-refresh"
                  type="button"
                  className="admin-refresh-btn"
                  onClick={fetchTopUpRequests}
                >
                  ↻ Refresh
                </button>
              </div>
            </div>

            {topupStatusMsg && <div className="admin-status-alert">{topupStatusMsg}</div>}

            <div className="admin-items-table-wrap">
              <table className="admin-table">
                <thead>
                  <tr>
                    <th>Request ID</th>
                    <th>Student</th>
                    <th>Amount</th>
                    <th>Status</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {topupRequests.length === 0 ? (
                    <tr>
                      <td colSpan="5" className="empty-table-cell">
                        No top-up requests yet.
                      </td>
                    </tr>
                  ) : (
                    topupRequests.map(req => (
                      <tr key={req.id}>
                        <td><strong>#{req.id}</strong></td>
                        <td>
                          <div>
                            <strong>{req.student_name}</strong>
                            <span className="table-dish-cn">ID: {req.student_id}</span>
                          </div>
                        </td>
                        <td><strong>₱{Number(req.amount).toFixed(2)}</strong></td>
                        <td>
                          <span className={`topup-status-pill ${req.status}`}>
                            {req.status.toUpperCase()}
                          </span>
                        </td>
                        <td>
                          {req.status === 'pending' ? (
                            <div className="topup-action-btns">
                              <button
                                id={`btn-admin-topup-approve-${req.id}`}
                                type="button"
                                className="admin-approve-btn"
                                onClick={() => setTopupAction({ req, action: 'approve' })}
                              >
                                Approve
                              </button>
                              <button
                                id={`btn-admin-topup-decline-${req.id}`}
                                type="button"
                                className="admin-delete-btn"
                                onClick={() => setTopupAction({ req, action: 'decline' })}
                              >
                                Decline
                              </button>
                            </div>
                          ) : (
                            <span className="processed-text">Processed</span>
                          )}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </main>
      )}

      {/* Custom Delete Confirmation Modal */}
      {itemToDelete && (
        <div className="custom-modal-overlay">
          <div className="custom-modal-card">
            <div className="modal-icon-badge warning">🗑️</div>
            <h3 className="custom-modal-title">Delete Product?</h3>
            <p className="custom-modal-sub">
              Are you sure you want to remove <strong>"{itemToDelete.name}"</strong> from SQLite? This cannot be undone.
            </p>
            <div className="modal-actions-row">
              <button
                id="btn-modal-delete-cancel"
                type="button"
                className="modal-secondary-btn"
                onClick={() => setItemToDelete(null)}
              >
                Cancel
              </button>
              <button
                id="btn-modal-delete-confirm"
                type="button"
                className="modal-danger-btn"
                onClick={confirmDeleteAction}
              >
                Yes, Delete Item
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Custom Approve / Decline Top-Up Modal */}
      {topupAction && (
        <div className="custom-modal-overlay">
          <div className="custom-modal-card">
            <div className={`modal-icon-badge ${topupAction.action === 'decline' ? 'warning' : ''}`}>
              {topupAction.action === 'approve' ? '💳' : '⚠️'}
            </div>
            <h3 className="custom-modal-title">
              {topupAction.action === 'approve' ? 'Approve Top-Up?' : 'Decline Top-Up?'}
            </h3>
            <p className="custom-modal-sub">
              {topupAction.action === 'approve'
                ? `Credit ₱${Number(topupAction.req.amount).toFixed(2)} to ${topupAction.req.student_name} (${topupAction.req.student_id})?`
                : `Decline ₱${Number(topupAction.req.amount).toFixed(2)} top-up request from ${topupAction.req.student_name}?`}
            </p>
            <div className="modal-actions-row">
              <button
                id="btn-modal-topup-action-cancel"
                type="button"
                className="modal-secondary-btn"
                onClick={() => setTopupAction(null)}
                disabled={isProcessingTopup}
              >
                Cancel
              </button>
              <button
                id="btn-modal-topup-action-confirm"
                type="button"
                className={topupAction.action === 'approve' ? 'modal-primary-btn' : 'modal-danger-btn'}
                onClick={confirmTopUpAction}
                disabled={isProcessingTopup}
              >
                {isProcessingTopup
                  ? 'Processing...'
                  : topupAction.action === 'approve'
                    ? 'Yes, Approve'
                    : 'Yes, Decline'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Custom Admin Exit Confirmation Modal */}
      {showExitModal && (
        <div className="custom-modal-overlay">
          <div className="custom-modal-card">
            <div className="modal-icon-badge warning">🔒</div>
            <h3 className="custom-modal-title">Exit Admin Portal?</h3>
            <p className="custom-modal-sub">
              Are you sure you want to exit and return to the customer kiosk?
            </p>
            <div className="modal-actions-row">
              <button
                id="btn-modal-admin-exit-cancel"
                type="button"
                className="modal-secondary-btn"
                onClick={() => setShowExitModal(false)}
              >
                Cancel
              </button>
              <button
                id="btn-modal-admin-exit-confirm"
                type="button"
                className="modal-danger-btn"
                onClick={() => {
                  setShowExitModal(false);
                  onBackToKiosk();
                }}
              >
                Yes, Exit
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}