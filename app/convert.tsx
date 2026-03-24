import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, ScrollView, Alert } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import GradientHeader from '@/components/ui/GradientHeader';
import AppButton from '@/components/ui/AppButton';
import AppInput from '@/components/ui/AppInput';
import { api, WalletBalance } from '@/services/api';
import { Colors, FontSize, FontWeight, Spacing, BorderRadius, Shadows } from '@/constants/theme';

export default function ConvertScreen() {
  const [amount, setAmount] = useState('');
  const [rate, setRate] = useState(0);
  const [wallet, setWallet] = useState<WalletBalance>({ usdt: 0, ngn: 0 });
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [rateData, walletData] = await Promise.all([
        api.getExchangeRate(),
        api.getWalletBalance(),
      ]);
      setRate(rateData);
      setWallet(walletData);
    } catch {}
  };

  const numAmount = parseFloat(amount) || 0;
  const fee = numAmount * 0.005;
  const netAmount = numAmount - fee;
  const ngnAmount = netAmount * rate;

  const handleConvert = async () => {
    if (numAmount <= 0) {
      Alert.alert('Invalid Amount', 'Please enter a valid amount');
      return;
    }
    if (numAmount > wallet.usdt) {
      Alert.alert('Insufficient Balance', 'You don\'t have enough USDT');
      return;
    }

    Alert.alert(
      'Confirm Conversion',
      `Convert ${numAmount.toFixed(2)} USDT to ₦${ngnAmount.toLocaleString('en-NG', { maximumFractionDigits: 0 })}?`,
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Convert',
          onPress: async () => {
            setLoading(true);
            try {
              await api.convertUsdtToNgn(numAmount);
              Alert.alert(
                'Conversion Successful! 🎉',
                `Converted ${numAmount.toFixed(2)} USDT to ₦${ngnAmount.toLocaleString('en-NG', { maximumFractionDigits: 0 })}`,
                [{ text: 'Done', onPress: () => router.back() }]
              );
            } catch (error: any) {
              Alert.alert('Conversion Failed', error.message);
            } finally {
              setLoading(false);
            }
          },
        },
      ]
    );
  };

  return (
    <View style={styles.container}>
      <GradientHeader title="Convert" subtitle="USDT → Nigerian Naira" showBack />
      <ScrollView style={styles.scroll} contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        {/* Rate card */}
        <View style={[styles.rateCard, Shadows.sm]}>
          <View style={styles.rateRow}>
            <Ionicons name="trending-up" size={18} color={Colors.success} />
            <Text style={styles.rateLabel}>Current Rate</Text>
          </View>
          <Text style={styles.rateValue}>1 USDT = ₦{rate.toLocaleString()}</Text>
        </View>

        {/* Balance info */}
        <View style={styles.balanceRow}>
          <Text style={styles.balanceLabel}>Available USDT</Text>
          <Text style={styles.balanceValue}>{wallet.usdt.toFixed(2)} USDT</Text>
        </View>

        {/* Amount input */}
        <AppInput
          label="Amount (USDT)"
          icon="logo-usd"
          placeholder="0.00"
          value={amount}
          onChangeText={setAmount}
          keyboardType="decimal-pad"
        />

        {/* Quick amount buttons */}
        <View style={styles.quickAmounts}>
          {['25%', '50%', '75%', 'Max'].map(pct => {
            const factor = pct === 'Max' ? 1 : parseInt(pct) / 100;
            return (
              <View key={pct} style={styles.quickBtnWrap}>
                <AppButton
                  title={pct}
                  variant="outline"
                  size="sm"
                  fullWidth
                  onPress={() => setAmount((wallet.usdt * factor).toFixed(2))}
                />
              </View>
            );
          })}
        </View>

        {/* Conversion summary */}
        {numAmount > 0 && (
          <View style={[styles.summaryCard, Shadows.sm]}>
            <Text style={styles.summaryTitle}>Conversion Summary</Text>
            <SummaryRow label="Amount" value={`${numAmount.toFixed(2)} USDT`} />
            <SummaryRow label="Fee (0.5%)" value={`${fee.toFixed(4)} USDT`} />
            <SummaryRow label="Rate" value={`₦${rate.toLocaleString()}`} />
            <View style={styles.divider} />
            <SummaryRow
              label="You'll receive"
              value={`₦${ngnAmount.toLocaleString('en-NG', { maximumFractionDigits: 0 })}`}
              highlight
            />
          </View>
        )}

        {/* Convert button */}
        <AppButton
          title="Convert to Naira"
          onPress={handleConvert}
          loading={loading}
          disabled={numAmount <= 0}
          size="lg"
          icon={<Ionicons name="swap-horizontal" size={20} color={Colors.white} />}
        />
      </ScrollView>
    </View>
  );
}

function SummaryRow({ label, value, highlight }: { label: string; value: string; highlight?: boolean }) {
  return (
    <View style={styles.summaryRow}>
      <Text style={[styles.summaryLabel, highlight && styles.summaryHighlight]}>{label}</Text>
      <Text style={[styles.summaryValue, highlight && styles.summaryHighlight]}>{value}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: Colors.background,
  },
  scroll: {
    flex: 1,
  },
  content: {
    paddingHorizontal: Spacing.xl,
    paddingTop: Spacing.xl,
    paddingBottom: Spacing.huge,
  },
  rateCard: {
    backgroundColor: Colors.success + '12',
    borderRadius: BorderRadius.lg,
    padding: Spacing.lg,
    marginBottom: Spacing.xl,
    borderWidth: 1,
    borderColor: Colors.success + '25',
  },
  rateRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.sm,
    marginBottom: Spacing.xs,
  },
  rateLabel: {
    fontSize: FontSize.sm,
    color: Colors.success,
    fontWeight: FontWeight.medium,
  },
  rateValue: {
    fontSize: FontSize.xl,
    fontWeight: FontWeight.bold,
    color: Colors.success,
  },
  balanceRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: Spacing.lg,
  },
  balanceLabel: {
    fontSize: FontSize.sm,
    color: Colors.textSecondary,
  },
  balanceValue: {
    fontSize: FontSize.sm,
    fontWeight: FontWeight.semibold,
    color: Colors.accent,
  },
  quickAmounts: {
    flexDirection: 'row',
    gap: Spacing.sm,
    marginBottom: Spacing.xxl,
  },
  quickBtnWrap: {
    flex: 1,
  },
  summaryCard: {
    backgroundColor: Colors.card,
    borderRadius: BorderRadius.xl,
    padding: Spacing.xl,
    marginBottom: Spacing.xxl,
    borderWidth: 1,
    borderColor: Colors.border + '40',
  },
  summaryTitle: {
    fontSize: FontSize.lg,
    fontWeight: FontWeight.semibold,
    color: Colors.text,
    marginBottom: Spacing.lg,
  },
  summaryRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: Spacing.md,
  },
  summaryLabel: {
    fontSize: FontSize.sm,
    color: Colors.textSecondary,
  },
  summaryValue: {
    fontSize: FontSize.sm,
    color: Colors.text,
    fontWeight: FontWeight.medium,
  },
  summaryHighlight: {
    fontSize: FontSize.lg,
    fontWeight: FontWeight.bold,
    color: Colors.success,
  },
  divider: {
    height: 1,
    backgroundColor: Colors.border + '40',
    marginVertical: Spacing.md,
  },
});
