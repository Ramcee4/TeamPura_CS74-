import path from 'path';
import express from 'express';
import cors from 'cors';
import Database from 'better-sqlite3';

const app = express();
const PORT = 5000;

app.use(cors());
app.use(express.json({ limit: '50mb' }));
app.use(express.urlencoded({ limit: '50mb', extended: true }));

// Automatically redirect root (localhost:5000) straight to the Vite kiosk frontend!
app.get('/', (req, res) => res.redirect('http://localhost:5173'));

// Initialize SQLite database (defaults to restaurant.db; overridable via DB_PATH for isolated testing)
const DB_PATH = path.resolve(process.env.DB_PATH || 'restaurant.db');
const db = new Database(DB_PATH);
db.pragma('journal_mode = WAL');

// Health endpoint for verifying active database isolation before automated tests run
app.get('/api/health', (req, res) => {
  res.json({ status: 'ok', dbPath: DB_PATH });
});

// ==========================================
// 1. CREATE EMPTY TABLES (ZERO SEED DATA)
// ==========================================
db.exec(`
  CREATE TABLE IF NOT EXISTS students (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT,
    contact_number TEXT NOT NULL,
    points INTEGER DEFAULT 50,
    balance REAL DEFAULT 0.00,
    lifetime_points INTEGER DEFAULT 50,
    orders_count INTEGER DEFAULT 0,
    member_tier TEXT DEFAULT 'Silver',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
  );

  CREATE TABLE IF NOT EXISTS menu (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    chinese_name TEXT,
    category TEXT NOT NULL,
    price REAL NOT NULL,
    description TEXT,
    image TEXT NOT NULL,
    tag TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
  );

  CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT NOT NULL,
    items TEXT NOT NULL,
    dining_option TEXT NOT NULL DEFAULT 'dine-in',
    payment_method TEXT NOT NULL DEFAULT 'cash',
    subtotal REAL NOT NULL,
    service_fee REAL NOT NULL,
    total REAL NOT NULL,
    points_earned INTEGER DEFAULT 0,
    status TEXT DEFAULT 'Confirmed',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
  );

  CREATE TABLE IF NOT EXISTS treats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    subtitle TEXT NOT NULL,
    cost_points INTEGER NOT NULL,
    icon_type TEXT NOT NULL
  );

  CREATE TABLE IF NOT EXISTS redemptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT NOT NULL,
    treat_title TEXT NOT NULL,
    points_spent INTEGER NOT NULL,
    redeemed_at DATETIME DEFAULT CURRENT_TIMESTAMP
  );

  CREATE TABLE IF NOT EXISTS topup_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT NOT NULL,
    student_name TEXT NOT NULL,
    amount REAL NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    processed_at DATETIME
  );
`);

// Safely add balance column (at ₱0.00) if upgrading your existing restaurant.db
const studentColumns = db.prepare('PRAGMA table_info(students)').all();
if (!studentColumns.some(col => col.name === 'balance')) {
  db.exec('ALTER TABLE students ADD COLUMN balance REAL DEFAULT 0.00');
}

console.log('✅ SQLite: Tables created. Student balance starts at ₱0.00 and Top-Up Requests are ready.');

// ==========================================
// 2. API ENDPOINTS (STORES REAL DATA ONLY)
// ==========================================

// --- MENU (ADDED ONLY BY ADMIN) ---

// 1. Get all menu items
app.get('/api/menu', (req, res) => {
  const items = db.prepare('SELECT * FROM menu ORDER BY id DESC').all();
  res.json(items);
});

// 2. Admin adds a product item into SQLite
app.post('/api/menu', (req, res) => {
  const { name, chinese_name, category, price, description, image, tag } = req.body;
  if (!name || !category || !price) {
    return res.status(400).json({ error: 'Name, Category, and Price are required.' });
  }

  const defaultImage = 'https://images.unsplash.com/photo-1541696432-82c6da8ce7bf?auto=format&fit=crop&w=600&q=80';

  const insert = db.prepare(`
    INSERT INTO menu (name, chinese_name, category, price, description, image, tag)
    VALUES (?, ?, ?, ?, ?, ?, ?)
  `);

  const info = insert.run(
    name,
    chinese_name || '',
    category,
    parseFloat(price),
    description || '',
    image || defaultImage,
    tag || ''
  );

  const newItem = db.prepare('SELECT * FROM menu WHERE id = ?').get(info.lastInsertRowid);
  res.json({ success: true, item: newItem });
});

// 3. Admin deletes a product item from SQLite
app.delete('/api/menu/:id', (req, res) => {
  const { id } = req.params;
  db.prepare('DELETE FROM menu WHERE id = ?').run(id);
  res.json({ success: true, message: 'Item deleted.' });
});

// --- STUDENTS (ADDED ONLY VIA REGISTRATION, STARTS AT ₱0.00 BALANCE) ---

// 4. Student Login (Checks if 7-digit Student ID exists in SQLite)
app.get('/api/students/:id', (req, res) => {
  const { id } = req.params;
  const student = db.prepare('SELECT * FROM students WHERE id = ?').get(String(id));

  if (!student) {
    return res.status(404).json({ error: 'Student ID not registered. Please register first.' });
  }
  res.json({ ...student, balance: Number(student.balance || 0) });
});

// 5. Student Registration (Stores real student in SQLite with 50 welcome points & ₱0.00 balance)
app.post('/api/students/register', (req, res) => {
  const { id, name, email, contact_number } = req.body;
  if (!id || !name || !contact_number) {
    return res.status(400).json({ error: 'ID, Name, and Contact Number are required.' });
  }

  try {
    db.prepare(`
      INSERT INTO students (id, name, email, contact_number, points, balance, lifetime_points, orders_count, member_tier)
      VALUES (?, ?, ?, ?, 50, 0.00, 50, 0, 'Silver')
    `).run(id, name, email || '', contact_number);

    const newStudent = db.prepare('SELECT * FROM students WHERE id = ?').get(id);
    res.json({ success: true, student: newStudent });
  } catch (err) {
    res.status(400).json({ error: 'This Student ID is already registered!' });
  }
});

// --- TOP-UP REQUESTS (STUDENT REQUESTS -> ADMIN APPROVES OR DECLINES) ---

// 6. Student submits a pending top-up request
app.post('/api/topups/request', (req, res) => {
  const { student_id, amount } = req.body;
  const parsedAmount = parseFloat(amount);

  if (!student_id || isNaN(parsedAmount) || parsedAmount <= 0) {
    return res.status(400).json({ error: 'Please enter a valid top-up amount greater than ₱0.' });
  }

  const student = db.prepare('SELECT * FROM students WHERE id = ?').get(String(student_id));
  if (!student) {
    return res.status(404).json({ error: 'Student account not found.' });
  }

  const info = db.prepare(`
    INSERT INTO topup_requests (student_id, student_name, amount, status)
    VALUES (?, ?, ?, 'pending')
  `).run(student.id, student.name, parsedAmount);

  const created = db.prepare('SELECT * FROM topup_requests WHERE id = ?').get(info.lastInsertRowid);
  res.json({ success: true, request: created });
});

// 7. Get a student's own top-up request history
app.get('/api/topups/student/:id', (req, res) => {
  const { id } = req.params;
  const requests = db.prepare(
    'SELECT * FROM topup_requests WHERE student_id = ? ORDER BY id DESC LIMIT 10'
  ).all(String(id));
  res.json(requests);
});

// 8. Admin gets all top-up requests (Pending shown first)
app.get('/api/topups', (req, res) => {
  const requests = db.prepare(`
    SELECT * FROM topup_requests
    ORDER BY CASE WHEN status = 'pending' THEN 0 ELSE 1 END, id DESC
  `).all();
  res.json(requests);
});

// 9. Admin approves a pending top-up request and adds balance to student
app.post('/api/topups/:id/approve', (req, res) => {
  const { id } = req.params;

  const approveTx = db.transaction(() => {
    const request = db.prepare('SELECT * FROM topup_requests WHERE id = ?').get(id);
    if (!request) {
      throw { status: 404, message: 'Top-up request not found.' };
    }
    if (request.status !== 'pending') {
      throw { status: 400, message: `Request already ${request.status}.` };
    }

    db.prepare(`
      UPDATE topup_requests
      SET status = 'approved', processed_at = CURRENT_TIMESTAMP
      WHERE id = ?
    `).run(id);

    db.prepare(`
      UPDATE students
      SET balance = COALESCE(balance, 0) + ?
      WHERE id = ?
    `).run(request.amount, request.student_id);

    const updatedRequest = db.prepare('SELECT * FROM topup_requests WHERE id = ?').get(id);
    const updatedStudent = db.prepare('SELECT * FROM students WHERE id = ?').get(request.student_id);
    return { updatedRequest, updatedStudent };
  });

  try {
    const result = approveTx();
    res.json({ success: true, ...result });
  } catch (err) {
    res.status(err.status || 500).json({ error: err.message || 'Failed to approve top-up.' });
  }
});

// 10. Admin declines a pending top-up request
app.post('/api/topups/:id/decline', (req, res) => {
  const { id } = req.params;
  const request = db.prepare('SELECT * FROM topup_requests WHERE id = ?').get(id);

  if (!request) {
    return res.status(404).json({ error: 'Top-up request not found.' });
  }
    if (request.status !== 'pending') {
    return res.status(400).json({ error: `Request already ${request.status}.` });
  }

  db.prepare(`
    UPDATE topup_requests
    SET status = 'declined', processed_at = CURRENT_TIMESTAMP
    WHERE id = ?
  `).run(id);

  const updatedRequest = db.prepare('SELECT * FROM topup_requests WHERE id = ?').get(id);
  res.json({ success: true, updatedRequest });
});

// --- ORDERS (STUDENT BALANCE, CASH, OR GCASH + POINTS EARNING) ---

// 11. Place Order with Student Balance, Cash, or GCash and award reward points
app.post('/api/orders', (req, res) => {
  const { student_id, items, dining_option, payment_method, total } = req.body;
  if (!items || !items.length) {
    return res.status(400).json({ error: 'Order items are required.' });
  }

  const subtotal = total / 1.05;
  const serviceFee = total - subtotal;
  // Award 1 point per ₱100 spent (minimum 1 point for any order)
  const pointsEarned = Math.max(1, Math.floor(total / 100));
  const method = payment_method || 'cash';

  const orderTx = db.transaction(() => {
    if (student_id && student_id !== 'GUEST') {
      const student = db.prepare('SELECT * FROM students WHERE id = ?').get(String(student_id));
      if (!student) {
        throw { status: 404, message: 'Student not found.' };
      }

      if (method === 'balance') {
        const currentBal = Number(student.balance || 0);
        if (currentBal < total) {
          throw {
            status: 400,
            message: `Insufficient student balance (₱${currentBal.toFixed(2)}). Please top up or pay with Cash / GCash.`
          };
        }
        db.prepare(`
          UPDATE students
          SET balance = COALESCE(balance, 0) - ?,
              points = points + ?,
              lifetime_points = lifetime_points + ?,
              orders_count = orders_count + 1
          WHERE id = ?
        `).run(total, pointsEarned, pointsEarned, String(student_id));
      } else {
        db.prepare(`
          UPDATE students
          SET points = points + ?,
              lifetime_points = lifetime_points + ?,
              orders_count = orders_count + 1
          WHERE id = ?
        `).run(pointsEarned, pointsEarned, String(student_id));
      }
    }

    const orderResult = db.prepare(`
      INSERT INTO orders (student_id, items, dining_option, payment_method, subtotal, service_fee, total, points_earned)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    `).run(
      student_id || 'GUEST',
      JSON.stringify(items),
      dining_option || 'dine-in',
      method,
      subtotal,
      serviceFee,
      total,
      pointsEarned
    );

    const updatedStudent = (student_id && student_id !== 'GUEST')
      ? db.prepare('SELECT * FROM students WHERE id = ?').get(String(student_id))
      : {
          id: 'GUEST',
          name: 'Guest',
          points: 0,
          balance: 0,
          lifetime_points: 0,
          orders_count: 1
        };

    return { orderId: orderResult.lastInsertRowid, updatedStudent };
  });

  try {
    const result = orderTx();
    res.json({
      success: true,
      orderId: result.orderId,
      pointsEarned,
      updatedStudent: result.updatedStudent,
      student: result.updatedStudent
    });
  } catch (err) {
    res.status(err.status || 500).json({ error: err.message || 'Failed to place order.' });
  }
});

// 12. Get recent orders log
app.get('/api/orders', (req, res) => {
  const orders = db.prepare('SELECT * FROM orders ORDER BY created_at DESC LIMIT 10').all();
  const parsed = orders.map(o => ({ ...o, items: JSON.parse(o.items) }));
  res.json(parsed);
});

// 13. Redeem a treat using student points
app.post('/api/treats/redeem', (req, res) => {
  const { student_id, treat_title, points_cost } = req.body;
  if (!student_id || !treat_title || points_cost === undefined) {
    return res.status(400).json({ error: 'Missing redemption details.' });
  }

  const sid = String(student_id);
  const cost = parseInt(points_cost, 10);

  const student = db.prepare('SELECT * FROM students WHERE id = ?').get(sid);
  if (!student) {
    return res.status(404).json({ error: 'Student not found.' });
  }

  if (student.points < cost) {
    return res.status(400).json({ error: 'Not enough points to redeem this treat.' });
  }

  db.prepare('UPDATE students SET points = points - ? WHERE id = ?').run(cost, sid);
  db.prepare('INSERT INTO redemptions (student_id, treat_title, points_spent) VALUES (?, ?, ?)').run(
    sid,
    treat_title,
    cost
  );

  const updatedStudent = db.prepare('SELECT * FROM students WHERE id = ?').get(sid);
  res.json({ success: true, updatedStudent, student: updatedStudent });
});

app.listen(PORT, '0.0.0.0', () => {
  console.log(`🚀 MING 24 Server running on port ${PORT}`);
});