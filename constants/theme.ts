/**
 * LexPay Design System
 * Blue/purple gradient fintech theme
 */

import { Platform } from 'react-native';

export const Colors = {
  // Brand Gradient
  primary: '#4F46E5',
  primaryLight: '#6366F1',
  secondary: '#7C3AED',
  secondaryLight: '#8B5CF6',

  // Accent
  accent: '#06B6D4',
  accentLight: '#22D3EE',

  // Semantic
  success: '#10B981',
  successLight: '#34D399',
  warning: '#F59E0B',
  warningLight: '#FBBF24',
  danger: '#EF4444',
  dangerLight: '#F87171',

  // Surfaces
  background: '#0F0B1E',
  surface: '#1A1432',
  surfaceLight: '#241E3E',
  card: '#1E1838',
  cardLight: '#2A2347',

  // Text
  text: '#F8FAFC',
  textSecondary: '#94A3B8',
  textMuted: '#64748B',
  textInverse: '#0F172A',

  // Borders
  border: '#334155',
  borderLight: '#475569',

  // Overlay
  overlay: 'rgba(0, 0, 0, 0.6)',
  glass: 'rgba(255, 255, 255, 0.08)',
  glassLight: 'rgba(255, 255, 255, 0.12)',
  glassStrong: 'rgba(255, 255, 255, 0.18)',
  glassBorder: 'rgba(255, 255, 255, 0.15)',

  white: '#FFFFFF',
  black: '#000000',
};

export const Gradients = {
  primary: ['#4F46E5', '#7C3AED'] as const,
  primaryReverse: ['#7C3AED', '#4F46E5'] as const,
  accent: ['#06B6D4', '#4F46E5'] as const,
  hero: ['#4F46E5', '#7C3AED', '#A855F7'] as const,
  headerGradient: ['#0D0B2E', '#1A1155', '#2D1B69'] as const,
  card: ['#1E1838', '#2A2347'] as const,
  walletUsdt: ['#1A6B54', '#26A17B', '#1A8C6A'] as const,
  walletNgn: ['#3730A3', '#4F46E5', '#7C3AED'] as const,
  success: ['#10B981', '#059669'] as const,
  surface: ['#1A1432', '#0F0B1E'] as const,
  rateCard: ['#1E1838', '#251F45'] as const,
};

export const Spacing = {
  xs: 4,
  sm: 8,
  md: 12,
  lg: 16,
  xl: 20,
  xxl: 24,
  xxxl: 32,
  huge: 48,
  massive: 64,
} as const;

export const BorderRadius = {
  sm: 8,
  md: 12,
  lg: 16,
  xl: 20,
  xxl: 24,
  full: 9999,
} as const;

export const FontSize = {
  xs: 11,
  sm: 13,
  md: 15,
  lg: 17,
  xl: 20,
  xxl: 24,
  xxxl: 30,
  hero: 36,
} as const;

export const FontWeight = {
  regular: '400' as const,
  medium: '500' as const,
  semibold: '600' as const,
  bold: '700' as const,
  extrabold: '800' as const,
};

export const Shadows = {
  sm: {
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.15,
    shadowRadius: 4,
    elevation: 2,
  },
  md: {
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.2,
    shadowRadius: 8,
    elevation: 4,
  },
  lg: {
    shadowColor: '#4F46E5',
    shadowOffset: { width: 0, height: 6 },
    shadowOpacity: 0.3,
    shadowRadius: 12,
    elevation: 8,
  },
  glow: {
    shadowColor: '#7C3AED',
    shadowOffset: { width: 0, height: 0 },
    shadowOpacity: 0.4,
    shadowRadius: 20,
    elevation: 10,
  },
  glowPrimary: {
    shadowColor: '#4F46E5',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.35,
    shadowRadius: 16,
    elevation: 8,
  },
};

export const Fonts = Platform.select({
  ios: {
    sans: 'System',
    mono: 'Menlo',
  },
  default: {
    sans: 'normal',
    mono: 'monospace',
  },
  web: {
    sans: "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif",
    mono: "SFMono-Regular, Menlo, Monaco, Consolas, 'Courier New', monospace",
  },
});
