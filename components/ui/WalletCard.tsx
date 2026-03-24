import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { Ionicons } from '@expo/vector-icons';
import { Colors, Gradients, FontSize, FontWeight, Spacing, BorderRadius, Shadows } from '@/constants/theme';

interface WalletCardProps {
  currency: 'USDT' | 'NGN';
  balance: number;
  label?: string;
}

export default function WalletCard({ currency, balance, label }: WalletCardProps) {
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
      <View style={styles.header}>
        <View style={styles.iconContainer}>
          <Ionicons name={icon} size={20} color={Colors.white} />
        </View>
        <Text style={styles.currencyLabel}>{label || `${currency} Balance`}</Text>
      </View>
      <Text style={styles.balance}>
        {symbol}{formattedBalance}
        {isUsdt && <Text style={styles.currencySymbol}> USDT</Text>}
      </Text>
      <View style={styles.decorativeCircle} />
      <View style={styles.decorativeCircle2} />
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
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: Spacing.md,
  },
  iconContainer: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: 'rgba(255,255,255,0.2)',
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: Spacing.sm,
  },
  currencyLabel: {
    fontSize: FontSize.sm,
    fontWeight: FontWeight.medium,
    color: 'rgba(255,255,255,0.85)',
  },
  balance: {
    fontSize: FontSize.xxxl,
    fontWeight: FontWeight.extrabold,
    color: Colors.white,
  },
  currencySymbol: {
    fontSize: FontSize.lg,
    fontWeight: FontWeight.medium,
  },
  decorativeCircle: {
    position: 'absolute',
    width: 120,
    height: 120,
    borderRadius: 60,
    backgroundColor: 'rgba(255,255,255,0.06)',
    top: -30,
    right: -20,
  },
  decorativeCircle2: {
    position: 'absolute',
    width: 80,
    height: 80,
    borderRadius: 40,
    backgroundColor: 'rgba(255,255,255,0.04)',
    bottom: -20,
    right: 40,
  },
});
