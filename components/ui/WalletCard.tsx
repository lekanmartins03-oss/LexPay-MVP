import React, { useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { Ionicons } from '@expo/vector-icons';
import { Colors, Gradients, FontSize, FontWeight, Spacing, BorderRadius, Shadows } from '@/constants/theme';

interface WalletCardProps {
  currency: 'USDT' | 'NGN';
  balance: number;
  label?: string;
}

export default function WalletCard({ currency, balance, label }: WalletCardProps) {
  const [visible, setVisible] = useState(true);
  const isUsdt = currency === 'USDT';
  const gradient = isUsdt ? Gradients.walletUsdt : Gradients.walletNgn;
  const icon = isUsdt ? 'logo-usd' : 'cash-outline';
  const symbol = isUsdt ? '' : '₦';
  const formattedBalance = isUsdt
    ? balance.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
    : balance.toLocaleString('en-NG', { minimumFractionDigits: 0, maximumFractionDigits: 0 });

  return (
    <LinearGradient
      colors={[...gradient]}
      start={{ x: 0, y: 0 }}
      end={{ x: 1, y: 1 }}
      style={[styles.card, Shadows.lg]}
    >
      {/* Glass overlay */}
      <View style={styles.glassOverlay} />

      <View style={styles.header}>
        <View style={styles.iconContainer}>
          <Ionicons name={icon} size={18} color={Colors.white} />
        </View>
        <Text style={styles.currencyLabel}>{label || `${currency} Balance`}</Text>
        <TouchableOpacity onPress={() => setVisible(!visible)} style={styles.eyeBtn}>
          <Ionicons name={visible ? 'eye-outline' : 'eye-off-outline'} size={18} color="rgba(255,255,255,0.7)" />
        </TouchableOpacity>
      </View>

      <View style={styles.balanceRow}>
        <Text style={styles.balance}>
          {visible ? `${symbol}${formattedBalance}` : '••••••'}
          {isUsdt && visible && <Text style={styles.currencySymbol}> USDT</Text>}
        </Text>
        <View style={styles.trendBadge}>
          <Ionicons name="trending-up" size={14} color={Colors.success} />
        </View>
      </View>

      {/* Decorative elements */}
      <View style={styles.decorativeCircle} />
      <View style={styles.decorativeCircle2} />
      <View style={styles.decorativeLine} />
    </LinearGradient>
  );
}

const styles = StyleSheet.create({
  card: {
    borderRadius: BorderRadius.xl,
    padding: Spacing.xl,
    marginBottom: Spacing.lg,
    overflow: 'hidden',
    position: 'relative',
    borderWidth: 1,
    borderColor: Colors.glassBorder,
  },
  glassOverlay: {
    ...StyleSheet.absoluteFillObject,
    backgroundColor: 'rgba(255,255,255,0.03)',
    borderRadius: BorderRadius.xl,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: Spacing.md,
  },
  iconContainer: {
    width: 30,
    height: 30,
    borderRadius: 15,
    backgroundColor: 'rgba(255,255,255,0.18)',
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: Spacing.sm,
  },
  currencyLabel: {
    fontSize: FontSize.sm,
    fontWeight: FontWeight.medium,
    color: 'rgba(255,255,255,0.85)',
    flex: 1,
  },
  eyeBtn: {
    width: 32,
    height: 32,
    justifyContent: 'center',
    alignItems: 'center',
  },
  balanceRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  balance: {
    fontSize: FontSize.xxxl,
    fontWeight: FontWeight.extrabold,
    color: Colors.white,
    letterSpacing: -0.5,
  },
  currencySymbol: {
    fontSize: FontSize.md,
    fontWeight: FontWeight.regular,
    color: 'rgba(255,255,255,0.7)',
  },
  trendBadge: {
    width: 28,
    height: 28,
    borderRadius: 14,
    backgroundColor: 'rgba(16,185,129,0.15)',
    justifyContent: 'center',
    alignItems: 'center',
  },
  decorativeCircle: {
    position: 'absolute',
    width: 140,
    height: 140,
    borderRadius: 70,
    backgroundColor: 'rgba(255,255,255,0.04)',
    top: -40,
    right: -30,
  },
  decorativeCircle2: {
    position: 'absolute',
    width: 90,
    height: 90,
    borderRadius: 45,
    backgroundColor: 'rgba(255,255,255,0.03)',
    bottom: -25,
    right: 50,
  },
  decorativeLine: {
    position: 'absolute',
    width: 60,
    height: 2,
    backgroundColor: 'rgba(255,255,255,0.08)',
    bottom: 16,
    left: 20,
    borderRadius: 1,
  },
});
