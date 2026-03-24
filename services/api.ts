/**
 * LexPay Mock API Service
 * Simulates backend calls for the MVP
 */

export interface User {
  id: string;
  email: string;
  phone: string;
  fullName: string;
  createdAt: string;
}

export interface WalletBalance {
  usdt: number;
  ngn: number;
}

export interface Transaction {
  id: string;
  type: 'deposit' | 'conversion' | 'withdrawal' | 'send';
  amount: number;
  currency: string;
  status: 'pending' | 'completed' | 'failed';
  date: string;
  description: string;
  reference?: string;
}

export interface SendResult {
  txHash: string;
  status: string;
  fee: number;
}

export interface BankDetails {
  bankName: string;
  accountNumber: string;
  accountName: string;
}

export interface ConversionResult {
  fromAmount: number;
  toAmount: number;
  rate: number;
  fee: number;
}

// Simulated delay
const delay = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));

// Mock data
const MOCK_RATE = 1580.0; // 1 USDT = 1580 NGN
const MOCK_WALLET_ADDRESS = 'TXqH5oKbCRe8mfP9wjLCWNBeDxPgEn4KZh';

const MOCK_TRANSACTIONS: Transaction[] = [
  {
    id: '1',
    type: 'deposit',
    amount: 500,
    currency: 'USDT',
    status: 'completed',
    date: '2026-03-16T10:30:00Z',
    description: 'USDT Deposit',
  },
  {
    id: '2',
    type: 'conversion',
    amount: 200,
    currency: 'USDT',
    status: 'completed',
    date: '2026-03-15T14:20:00Z',
    description: 'Converted 200 USDT → ₦316,000',
  },
  {
    id: '3',
    type: 'withdrawal',
    amount: 150000,
    currency: 'NGN',
    status: 'completed',
    date: '2026-03-14T09:15:00Z',
    description: 'Withdrawal to GTBank',
  },
  {
    id: '4',
    type: 'deposit',
    amount: 1000,
    currency: 'USDT',
    status: 'completed',
    date: '2026-03-13T16:45:00Z',
    description: 'USDT Deposit',
  },
  {
    id: '5',
    type: 'conversion',
    amount: 300,
    currency: 'USDT',
    status: 'completed',
    date: '2026-03-12T11:00:00Z',
    description: 'Converted 300 USDT → ₦474,000',
  },
  {
    id: '6',
    type: 'withdrawal',
    amount: 250000,
    currency: 'NGN',
    status: 'pending',
    date: '2026-03-11T13:30:00Z',
    description: 'Withdrawal to Access Bank',
  },
  {
    id: '7',
    type: 'send',
    amount: 50,
    currency: 'USDT',
    status: 'completed',
    date: '2026-03-10T16:45:00Z',
    description: 'Sent to TXqH5...4KZh',
  },
  {
    id: '8',
    type: 'deposit',
    amount: 100,
    currency: 'USDT',
    status: 'failed',
    date: '2026-03-10T08:20:00Z',
    description: 'USDT Deposit (Failed)',
  },
];

const NIGERIAN_BANKS = [
  'Access Bank',
  'Zenith Bank',
  'GTBank (Guaranty Trust)',
  'First Bank of Nigeria',
  'UBA (United Bank for Africa)',
  'Fidelity Bank',
  'Union Bank',
  'Sterling Bank',
  'Wema Bank',
  'Stanbic IBTC Bank',
  'Polaris Bank',
  'Keystone Bank',
  'Ecobank Nigeria',
  'FCMB (First City Monument Bank)',
  'Jaiz Bank',
  'Providus Bank',
  'Opay',
  'Kuda Bank',
  'Palmpay',
  'Moniepoint',
];

export const api = {
  // Auth
  async login(email: string, password: string): Promise<{ user: User; token: string }> {
    await delay(1200);
    if (!email || !password) throw new Error('Email and password are required');
    return {
      user: {
        id: 'usr_001',
        email,
        phone: '+234 801 234 5678',
        fullName: 'John Adeyemi',
        createdAt: '2026-01-15T00:00:00Z',
      },
      token: 'mock_jwt_token_' + Date.now(),
    };
  },

  async signup(email: string, phone: string, password: string): Promise<{ user: User; token: string }> {
    await delay(1500);
    if (!email || !phone || !password) throw new Error('All fields are required');
    if (password.length < 6) throw new Error('Password must be at least 6 characters');
    return {
      user: {
        id: 'usr_' + Date.now(),
        email,
        phone,
        fullName: 'New User',
        createdAt: new Date().toISOString(),
      },
      token: 'mock_jwt_token_' + Date.now(),
    };
  },

  // Wallet
  async getWalletBalance(): Promise<WalletBalance> {
    await delay(800);
    return { usdt: 1250.50, ngn: 485000.0 };
  },

  async getDepositAddress(): Promise<string> {
    await delay(500);
    return MOCK_WALLET_ADDRESS;
  },

  // Exchange
  async getExchangeRate(): Promise<number> {
    await delay(300);
    return MOCK_RATE;
  },

  async convertUsdtToNgn(amount: number): Promise<ConversionResult> {
    await delay(1500);
    if (amount <= 0) throw new Error('Amount must be greater than 0');
    if (amount > 1250.50) throw new Error('Insufficient USDT balance');
    const fee = amount * 0.005; // 0.5% fee
    const netAmount = amount - fee;
    return {
      fromAmount: amount,
      toAmount: netAmount * MOCK_RATE,
      rate: MOCK_RATE,
      fee,
    };
  },

  // Withdrawal
  async withdrawNgn(bankDetails: BankDetails, amount: number): Promise<{ reference: string; status: string }> {
    await delay(2000);
    if (amount <= 0) throw new Error('Amount must be greater than 0');
    if (amount > 485000) throw new Error('Insufficient NGN balance');
    if (!bankDetails.bankName || !bankDetails.accountNumber || !bankDetails.accountName) {
      throw new Error('All bank details are required');
    }
    return {
      reference: 'WTH_' + Date.now(),
      status: 'pending',
    };
  },

  async verifyBankAccount(bankName: string, accountNumber: string): Promise<string> {
    await delay(1000);
    if (accountNumber.length !== 10) throw new Error('Account number must be 10 digits');
    return 'ADEYEMI JOHN OLAWALE';
  },

  // Transactions
  // Send crypto
  async sendCrypto(address: string, amount: number, network: string): Promise<SendResult> {
    await delay(2000);
    if (!address || address.length < 30) throw new Error('Invalid wallet address');
    if (amount <= 0) throw new Error('Amount must be greater than 0');
    const fees: Record<string, number> = { trc20: 1.0, erc20: 5.0, bep20: 0.5 };
    const fee = fees[network] || 1.0;
    if (amount + fee > 1250.50) throw new Error('Insufficient USDT balance (including network fee)');
    return {
      txHash: '0x' + Math.random().toString(16).slice(2, 14) + '...' + Math.random().toString(16).slice(2, 6),
      status: 'pending',
      fee,
    };
  },

  async getTransactions(filter?: 'all' | 'deposit' | 'conversion' | 'withdrawal' | 'send'): Promise<Transaction[]> {
    await delay(600);
    if (!filter || filter === 'all') return MOCK_TRANSACTIONS;
    return MOCK_TRANSACTIONS.filter(t => t.type === filter);
  },

  // Banks
  getBanks(): string[] {
    return NIGERIAN_BANKS;
  },
};
