import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { Colors, FontSize, FontWeight, Spacing, BorderRadius } from '@/constants/theme';

interface TransactionItemProps {
  type: 'deposit' | 'conversion' | 'withdrawal' | 'send';
  amount: number;
  currency: string;
  status: 'pending' | 'completed' | 'failed';
  date: string;
  description: string;
}

const typeConfig = {
  deposit: {
    icon: 'arrow-down-circle' as const,
    color: Colors.success,
    bgColor: 'rgba(16, 185, 129, 0.12)',
    prefix: '+',
  },
  conversion: {
    icon: 'swap-horizontal-outline' as const,
    color: Colors.accent,
    bgColor: 'rgba(6, 182, 212, 0.12)',
    prefix: '',
  },
  withdrawal: {
    icon: 'arrow-up-circle' as const,
    color: Colors.warning,
    bgColor: 'rgba(245, 158, 11, 0.12)',
    prefix: '-',
  },
  send: {
    icon: 'send-outline' as const,
    color: Colors.secondary,
    bgColor: 'rgba(124, 58, 237, 0.12)',
    prefix: '-',
  },
};

const statusConfig = {
  pending: { color: Colors.warning, label: 'Pending' },
  completed: { color: Colors.success, label: 'Completed' },
  failed: { color: Colors.danger, label: 'Failed' },
};

export default function TransactionItem({ type, amount, currency, status, date, description }: TransactionItemProps) {
  const config = typeConfig[type];
  const statusInfo = statusConfig[status];
  const symbol = currency === 'NGN' ? '₦' : '';
  const suffix = currency === 'USDT' ? ' USDT' : '';
  const formattedAmount = currency === 'NGN'
    ? amount.toLocaleString('en-NG', { maximumFractionDigits: 0 })
    : amount.toLocaleString('en-US', { minimumFractionDigits: 2 });
  const formattedDate = new Date(date).toLocaleDateString('en-NG', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  });

  return (
    <View style={styles.container}>
      <View style={[styles.iconWrap, { backgroundColor: config.bgColor }]}>
        <Ionicons name={config.icon} size={20} color={config.color} />
      </View>
      <View style={styles.details}>
        <Text style={styles.description} numberOfLines={1}>{description}</Text>
        <Text style={styles.date}>{formattedDate}</Text>
      </View>
      <View style={styles.right}>
        <Text style={[styles.amount, { color: config.color }]}>
          {config.prefix}{symbol}{formattedAmount}{suffix}
        </Text>
        <View style={[styles.statusBadge, { backgroundColor: statusInfo.color + '18' }]}>
          <View style={[styles.statusDot, { backgroundColor: statusInfo.color }]} />
          <Text style={[styles.statusText, { color: statusInfo.color }]}>{statusInfo.label}</Text>
        </View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: Spacing.lg,
    borderBottomWidth: 1,
    borderBottomColor: Colors.border + '25',
  },
  iconWrap: {
    width: 42,
    height: 42,
    borderRadius: 14,
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: Spacing.md,
  },
  details: {
    flex: 1,
  },
  description: {
    fontSize: FontSize.md,
    fontWeight: FontWeight.semibold,
    color: Colors.text,
    marginBottom: 3,
    letterSpacing: 0.1,
  },
  date: {
    fontSize: FontSize.xs,
    color: Colors.textMuted,
    letterSpacing: 0.2,
  },
  right: {
    alignItems: 'flex-end',
  },
  amount: {
    fontSize: FontSize.md,
    fontWeight: FontWeight.bold,
    marginBottom: 5,
    letterSpacing: -0.3,
  },
  statusBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: Spacing.sm,
    paddingVertical: 3,
    borderRadius: BorderRadius.full,
  },
  statusDot: {
    width: 5,
    height: 5,
    borderRadius: 2.5,
    marginRight: 4,
  },
  statusText: {
    fontSize: 10,
    fontWeight: FontWeight.semibold,
    letterSpacing: 0.3,
    textTransform: 'uppercase',
  },
});
