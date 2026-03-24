import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  RefreshControl,
  TouchableOpacity,
} from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import WalletCard from '@/components/ui/WalletCard';
import QuickAction from '@/components/ui/QuickAction';
import TransactionItem from '@/components/ui/TransactionItem';
import { useAuth } from '@/context/AuthContext';
import { api, Transaction, WalletBalance } from '@/services/api';
import { Colors, Gradients, FontSize, FontWeight, Spacing, BorderRadius, Shadows } from '@/constants/theme';

export default function DashboardScreen() {
  const insets = useSafeAreaInsets();
  const { user } = useAuth();
  const [wallet, setWallet] = useState<WalletBalance>({ usdt: 0, ngn: 0 });
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [refreshing, setRefreshing] = useState(false);

  const loadData = async () => {
    try {
      const [walletData, txData] = await Promise.all([
        api.getWalletBalance(),
        api.getTransactions(),
      ]);
      setWallet(walletData);
      setTransactions(txData.slice(0, 4));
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

  const firstName = user?.fullName?.split(' ')[0] || 'User';

  return (
    <View style={styles.container}>
      <ScrollView
        showsVerticalScrollIndicator={false}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={Colors.primary} />}
      >
        {/* Header */}
        <LinearGradient
          colors={[...Gradients.primary]}
          start={{ x: 0, y: 0 }}
          end={{ x: 1, y: 1 }}
          style={[styles.header, { paddingTop: insets.top + Spacing.lg }]}
        >
          <View style={styles.headerTop}>
            <View>
              <Text style={styles.greeting}>Hello, {firstName} 👋</Text>
              <Text style={styles.greetingSub}>Welcome back to LexPay</Text>
            </View>
            <TouchableOpacity style={styles.notifBtn}>
              <Ionicons name="notifications-outline" size={22} color={Colors.white} />
              <View style={styles.notifDot} />
            </TouchableOpacity>
          </View>
        </LinearGradient>

        <View style={styles.content}>
          {/* Wallet Cards */}
          <View style={styles.cardsContainer}>
            <WalletCard currency="USDT" balance={wallet.usdt} />
            <WalletCard currency="NGN" balance={wallet.ngn} />
          </View>

          {/* Quick Actions */}
          <View style={[styles.section, styles.quickActions]}>
            <QuickAction
              icon="arrow-down-circle-outline"
              label="Deposit"
              gradient={Gradients.walletUsdt}
              onPress={() => router.push('/deposit')}
            />
            <QuickAction
              icon="send-outline"
              label="Send"
              gradient={Gradients.primaryReverse}
              onPress={() => router.push('/send')}
            />
            <QuickAction
              icon="swap-horizontal-outline"
              label="Convert"
              gradient={Gradients.primary}
              onPress={() => router.push('/convert')}
            />
            <QuickAction
              icon="arrow-up-circle-outline"
              label="Withdraw"
              gradient={Gradients.accent}
              onPress={() => router.push('/withdraw')}
            />
            <QuickAction
              icon="time-outline"
              label="History"
              onPress={() => router.push('/(tabs)/history')}
            />
          </View>

          {/* Recent Transactions */}
          <View style={styles.section}>
            <View style={styles.sectionHeader}>
              <Text style={styles.sectionTitle}>Recent Transactions</Text>
              <TouchableOpacity onPress={() => router.push('/(tabs)/history')}>
                <Text style={styles.seeAll}>See All</Text>
              </TouchableOpacity>
            </View>
            <View style={[styles.card, Shadows.sm]}>
              {transactions.length > 0 ? (
                transactions.map(tx => (
                  <TransactionItem
                    key={tx.id}
                    type={tx.type as 'deposit' | 'conversion' | 'withdrawal' | 'send'}
                    amount={tx.amount}
                    currency={tx.currency}
                    status={tx.status}
                    date={tx.date}
                    description={tx.description}
                  />
                ))
              ) : (
                <View style={styles.emptyState}>
                  <Ionicons name="receipt-outline" size={40} color={Colors.textMuted} />
                  <Text style={styles.emptyText}>No transactions yet</Text>
                </View>
              )}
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
  header: {
    paddingHorizontal: Spacing.xl,
    paddingBottom: Spacing.xxxl,
  },
  headerTop: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  greeting: {
    fontSize: FontSize.xl,
    fontWeight: FontWeight.bold,
    color: Colors.white,
  },
  greetingSub: {
    fontSize: FontSize.sm,
    color: 'rgba(255,255,255,0.7)',
    marginTop: 2,
  },
  notifBtn: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: 'rgba(255,255,255,0.15)',
    justifyContent: 'center',
    alignItems: 'center',
    position: 'relative',
  },
  notifDot: {
    position: 'absolute',
    top: 10,
    right: 10,
    width: 7,
    height: 7,
    borderRadius: 3.5,
    backgroundColor: Colors.danger,
    borderWidth: 1.5,
    borderColor: Colors.primary,
  },
  content: {
    paddingHorizontal: Spacing.xl,
    marginTop: -Spacing.lg,
  },
  cardsContainer: {
    marginBottom: Spacing.sm,
  },
  section: {
    marginBottom: Spacing.xxl,
  },
  quickActions: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    backgroundColor: Colors.card,
    borderRadius: BorderRadius.xl,
    padding: Spacing.xl,
    borderWidth: 1,
    borderColor: Colors.border + '40',
  },
  sectionHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: Spacing.lg,
  },
  sectionTitle: {
    fontSize: FontSize.lg,
    fontWeight: FontWeight.semibold,
    color: Colors.text,
  },
  seeAll: {
    fontSize: FontSize.sm,
    color: Colors.primary,
    fontWeight: FontWeight.medium,
  },
  card: {
    backgroundColor: Colors.card,
    borderRadius: BorderRadius.xl,
    padding: Spacing.lg,
    borderWidth: 1,
    borderColor: Colors.border + '40',
  },
  emptyState: {
    alignItems: 'center',
    paddingVertical: Spacing.xxxl,
  },
  emptyText: {
    fontSize: FontSize.md,
    color: Colors.textMuted,
    marginTop: Spacing.md,
  },
});
