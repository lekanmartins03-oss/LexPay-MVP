import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, ScrollView, RefreshControl } from 'react-native';
import { router } from 'expo-router';
import GradientHeader from '@/components/ui/GradientHeader';
import WalletCard from '@/components/ui/WalletCard';
import AppButton from '@/components/ui/AppButton';
import { Ionicons } from '@expo/vector-icons';
import { api, WalletBalance } from '@/services/api';
import { Colors, FontSize, FontWeight, Spacing, BorderRadius, Shadows } from '@/constants/theme';

export default function WalletScreen() {
  const [wallet, setWallet] = useState<WalletBalance>({ usdt: 0, ngn: 0 });
  const [rate, setRate] = useState(0);
  const [refreshing, setRefreshing] = useState(false);

  const loadData = async () => {
    try {
      const [walletData, rateData] = await Promise.all([
        api.getWalletBalance(),
        api.getExchangeRate(),
      ]);
      setWallet(walletData);
      setRate(rateData);
    } catch {}
  };

  useEffect(() => {
    loadData();
  }, []);

  const onRefresh = async () => {
    setRefreshing(true);
    await loadData();
    setRefreshing(false);
  };

  const totalInNgn = wallet.usdt * rate + wallet.ngn;

  return (
    <View style={styles.container}>
      <GradientHeader title="Wallet" subtitle="Manage your balances" />
      <ScrollView
        style={styles.scroll}
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={Colors.primary} />}
      >
        {/* Total portfolio */}
        <View style={[styles.portfolioCard, Shadows.md]}>
          <Text style={styles.portfolioLabel}>Total Portfolio Value</Text>
          <Text style={styles.portfolioValue}>
            ₦{totalInNgn.toLocaleString('en-NG', { maximumFractionDigits: 0 })}
          </Text>
          <View style={styles.rateRow}>
            <Ionicons name="trending-up" size={14} color={Colors.success} />
            <Text style={styles.rateText}>1 USDT = ₦{rate.toLocaleString()}</Text>
          </View>
        </View>

        {/* Balances */}
        <WalletCard currency="USDT" balance={wallet.usdt} />
        <WalletCard currency="NGN" balance={wallet.ngn} />

        {/* Action buttons */}
        <View style={styles.actions}>
          <View style={styles.row}>
            <View style={styles.halfBtn}>
              <AppButton
                title="Deposit USDT"
                onPress={() => router.push('/deposit')}
                icon={<Ionicons name="arrow-down-circle-outline" size={18} color={Colors.white} />}
              />
            </View>
            <View style={styles.halfBtn}>
              <AppButton
                title="Send Crypto"
                onPress={() => router.push('/send')}
                icon={<Ionicons name="send-outline" size={18} color={Colors.white} />}
              />
            </View>
          </View>
          <View style={styles.row}>
            <View style={styles.halfBtn}>
              <AppButton
                title="Convert"
                onPress={() => router.push('/convert')}
                variant="outline"
                icon={<Ionicons name="swap-horizontal-outline" size={18} color={Colors.primary} />}
              />
            </View>
            <View style={styles.halfBtn}>
              <AppButton
                title="Withdraw"
                onPress={() => router.push('/withdraw')}
                variant="outline"
                icon={<Ionicons name="arrow-up-circle-outline" size={18} color={Colors.primary} />}
              />
            </View>
          </View>
        </View>
      </ScrollView>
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
  scrollContent: {
    paddingHorizontal: Spacing.xl,
    paddingTop: Spacing.xl,
    paddingBottom: Spacing.huge,
  },
  portfolioCard: {
    backgroundColor: Colors.card,
    borderRadius: BorderRadius.xl,
    padding: Spacing.xl,
    marginBottom: Spacing.xl,
    borderWidth: 1,
    borderColor: Colors.border + '40',
    alignItems: 'center',
  },
  portfolioLabel: {
    fontSize: FontSize.sm,
    color: Colors.textSecondary,
    fontWeight: FontWeight.medium,
    marginBottom: Spacing.sm,
  },
  portfolioValue: {
    fontSize: FontSize.hero,
    fontWeight: FontWeight.extrabold,
    color: Colors.text,
    marginBottom: Spacing.sm,
  },
  rateRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.xs,
  },
  rateText: {
    fontSize: FontSize.xs,
    color: Colors.success,
    fontWeight: FontWeight.medium,
  },
  actions: {
    marginTop: Spacing.lg,
    gap: Spacing.md,
  },
  row: {
    flexDirection: 'row',
    gap: Spacing.md,
  },
  halfBtn: {
    flex: 1,
  },
});
