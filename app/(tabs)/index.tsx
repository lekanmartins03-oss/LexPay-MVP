import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  RefreshControl,
  TouchableOpacity,
  Image,
  Animated,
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
  const [pulseAnim] = useState(new Animated.Value(1));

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
    // Pulse animation for live indicator
    const pulse = Animated.loop(
      Animated.sequence([
        Animated.timing(pulseAnim, { toValue: 0.4, duration: 1000, useNativeDriver: true }),
        Animated.timing(pulseAnim, { toValue: 1, duration: 1000, useNativeDriver: true }),
      ])
    );
    pulse.start();
    return () => pulse.stop();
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
          colors={[...Gradients.headerGradient]}
          start={{ x: 0, y: 0 }}
          end={{ x: 1, y: 1 }}
          style={[styles.header, { paddingTop: insets.top + Spacing.md }]}
        >
          {/* Header Top Row: Logo + Notifications */}
          <View style={styles.headerTopRow}>
            <Image
              source={require('@/assets/images/lexpay-logo.png')}
              style={styles.headerLogo}
              resizeMode="contain"
            />
            <View style={styles.headerActions}>
              <TouchableOpacity style={styles.notifBtn}>
                <Ionicons name="notifications-outline" size={20} color={Colors.white} />
                <View style={styles.notifDot} />
              </TouchableOpacity>
            </View>
          </View>

          {/* Greeting */}
          <View style={styles.greetingSection}>
            <View>
              <Text style={styles.greeting}>Hello, {firstName} 👋</Text>
              <Text style={styles.greetingSub}>Welcome back to LexPay</Text>
            </View>
            <TouchableOpacity style={styles.avatarBtn}>
              <LinearGradient
                colors={[...Gradients.primary]}
                style={styles.avatarGradient}
              >
                <Text style={styles.avatarText}>
                  {firstName.charAt(0).toUpperCase()}
                </Text>
              </LinearGradient>
            </TouchableOpacity>
          </View>

          {/* Decorative elements in header */}
          <View style={styles.headerDecorCircle1} />
          <View style={styles.headerDecorCircle2} />
        </LinearGradient>

        <View style={styles.content}>
          {/* Wallet Cards */}
          <View style={styles.cardsContainer}>
            <WalletCard currency="USDT" balance={wallet.usdt} />
            <WalletCard currency="NGN" balance={wallet.ngn} />
          </View>

          {/* Quick Actions */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Quick Actions</Text>
            <View style={[styles.quickActions, Shadows.sm]}>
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
          </View>

          {/* Market Rate Card */}
          <View style={styles.section}>
            <LinearGradient
              colors={[...Gradients.rateCard]}
              start={{ x: 0, y: 0 }}
              end={{ x: 1, y: 1 }}
              style={[styles.rateCard, Shadows.sm]}
            >
              <View style={styles.rateHeader}>
                <View style={styles.rateIconWrap}>
                  <Ionicons name="trending-up" size={18} color={Colors.accent} />
                </View>
                <Text style={styles.rateTitle}>USDT / NGN Rate</Text>
                <View style={styles.liveBadge}>
                  <Animated.View style={[styles.liveDot, { opacity: pulseAnim }]} />
                  <Text style={styles.liveText}>LIVE</Text>
                </View>
              </View>
              <View style={styles.rateContent}>
                <Text style={styles.rateValue}>₦1,580</Text>
                <Text style={styles.rateLabel}>per 1 USDT</Text>
              </View>
              <View style={styles.rateFooter}>
                <View style={styles.rateChange}>
                  <Ionicons name="caret-up" size={12} color={Colors.success} />
                  <Text style={styles.rateChangeText}>+0.8% today</Text>
                </View>
                <TouchableOpacity
                  onPress={() => router.push('/convert')}
                  style={styles.rateAction}
                >
                  <Text style={styles.rateActionText}>Convert Now</Text>
                  <Ionicons name="arrow-forward" size={14} color={Colors.accent} />
                </TouchableOpacity>
              </View>
            </LinearGradient>
          </View>

          {/* Recent Transactions */}
          <View style={styles.section}>
            <View style={styles.sectionHeader}>
              <Text style={styles.sectionTitle}>Recent Transactions</Text>
              <TouchableOpacity
                onPress={() => router.push('/(tabs)/history')}
                style={styles.seeAllBtn}
              >
                <Text style={styles.seeAll}>See All</Text>
                <Ionicons name="chevron-forward" size={14} color={Colors.primary} />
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
                  <View style={styles.emptyIconWrap}>
                    <Ionicons name="receipt-outline" size={36} color={Colors.textMuted} />
                  </View>
                  <Text style={styles.emptyTitle}>No transactions yet</Text>
                  <Text style={styles.emptyText}>Your transaction history will appear here</Text>
                  <TouchableOpacity
                    onPress={() => router.push('/deposit')}
                    style={styles.emptyAction}
                  >
                    <Text style={styles.emptyActionText}>Make your first deposit</Text>
                    <Ionicons name="arrow-forward" size={14} color={Colors.primary} />
                  </TouchableOpacity>
                </View>
              )}
            </View>
          </View>

          {/* Bottom spacing */}
          <View style={{ height: Spacing.xxxl }} />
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
    paddingBottom: Spacing.xxxl + 8,
    overflow: 'hidden',
    position: 'relative',
  },
  headerTopRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: Spacing.xl,
  },
  headerLogo: {
    width: 110,
    height: 30,
  },
  headerActions: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.sm,
  },
  notifBtn: {
    width: 38,
    height: 38,
    borderRadius: 19,
    backgroundColor: 'rgba(255,255,255,0.1)',
    justifyContent: 'center',
    alignItems: 'center',
    position: 'relative',
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.08)',
  },
  notifDot: {
    position: 'absolute',
    top: 9,
    right: 9,
    width: 7,
    height: 7,
    borderRadius: 3.5,
    backgroundColor: Colors.danger,
    borderWidth: 1.5,
    borderColor: '#1A1155',
  },
  greetingSection: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  greeting: {
    fontSize: FontSize.xxl,
    fontWeight: FontWeight.bold,
    color: Colors.white,
    letterSpacing: -0.3,
  },
  greetingSub: {
    fontSize: FontSize.sm,
    color: 'rgba(255,255,255,0.6)',
    marginTop: 3,
    letterSpacing: 0.2,
  },
  avatarBtn: {
    borderRadius: 22,
    overflow: 'hidden',
  },
  avatarGradient: {
    width: 44,
    height: 44,
    borderRadius: 22,
    justifyContent: 'center',
    alignItems: 'center',
    borderWidth: 2,
    borderColor: 'rgba(255,255,255,0.2)',
  },
  avatarText: {
    fontSize: FontSize.lg,
    fontWeight: FontWeight.bold,
    color: Colors.white,
  },
  headerDecorCircle1: {
    position: 'absolute',
    width: 200,
    height: 200,
    borderRadius: 100,
    backgroundColor: 'rgba(79, 70, 229, 0.15)',
    top: -60,
    right: -50,
  },
  headerDecorCircle2: {
    position: 'absolute',
    width: 120,
    height: 120,
    borderRadius: 60,
    backgroundColor: 'rgba(124, 58, 237, 0.1)',
    bottom: -20,
    left: -30,
  },
  content: {
    paddingHorizontal: Spacing.xl,
    marginTop: -Spacing.lg,
  },
  cardsContainer: {
    marginBottom: Spacing.xs,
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
    paddingVertical: Spacing.xxl,
    borderWidth: 1,
    borderColor: Colors.glassBorder,
  },
  sectionHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: Spacing.lg,
  },
  sectionTitle: {
    fontSize: FontSize.lg,
    fontWeight: FontWeight.bold,
    color: Colors.text,
    letterSpacing: -0.2,
    marginBottom: Spacing.md,
  },
  seeAllBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 2,
    marginBottom: Spacing.md,
  },
  seeAll: {
    fontSize: FontSize.sm,
    color: Colors.primary,
    fontWeight: FontWeight.semibold,
  },
  card: {
    backgroundColor: Colors.card,
    borderRadius: BorderRadius.xl,
    padding: Spacing.lg,
    borderWidth: 1,
    borderColor: Colors.glassBorder,
  },
  // Market Rate Card
  rateCard: {
    borderRadius: BorderRadius.xl,
    padding: Spacing.xl,
    borderWidth: 1,
    borderColor: Colors.glassBorder,
  },
  rateHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: Spacing.lg,
  },
  rateIconWrap: {
    width: 32,
    height: 32,
    borderRadius: 10,
    backgroundColor: 'rgba(6, 182, 212, 0.12)',
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: Spacing.sm,
  },
  rateTitle: {
    fontSize: FontSize.sm,
    fontWeight: FontWeight.semibold,
    color: Colors.textSecondary,
    flex: 1,
    letterSpacing: 0.5,
    textTransform: 'uppercase',
  },
  liveBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: 'rgba(16, 185, 129, 0.12)',
    paddingHorizontal: Spacing.sm,
    paddingVertical: 3,
    borderRadius: BorderRadius.full,
    gap: 4,
  },
  liveDot: {
    width: 6,
    height: 6,
    borderRadius: 3,
    backgroundColor: Colors.success,
  },
  liveText: {
    fontSize: 9,
    fontWeight: FontWeight.bold,
    color: Colors.success,
    letterSpacing: 1,
  },
  rateContent: {
    marginBottom: Spacing.md,
  },
  rateValue: {
    fontSize: FontSize.hero,
    fontWeight: FontWeight.extrabold,
    color: Colors.white,
    letterSpacing: -1,
  },
  rateLabel: {
    fontSize: FontSize.sm,
    color: Colors.textMuted,
    marginTop: 2,
  },
  rateFooter: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingTop: Spacing.md,
    borderTopWidth: 1,
    borderTopColor: Colors.border + '30',
  },
  rateChange: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 3,
  },
  rateChangeText: {
    fontSize: FontSize.sm,
    color: Colors.success,
    fontWeight: FontWeight.semibold,
  },
  rateAction: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  rateActionText: {
    fontSize: FontSize.sm,
    color: Colors.accent,
    fontWeight: FontWeight.semibold,
  },
  // Empty state
  emptyState: {
    alignItems: 'center',
    paddingVertical: Spacing.xxxl,
  },
  emptyIconWrap: {
    width: 64,
    height: 64,
    borderRadius: 32,
    backgroundColor: Colors.glass,
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: Spacing.lg,
  },
  emptyTitle: {
    fontSize: FontSize.lg,
    fontWeight: FontWeight.semibold,
    color: Colors.text,
    marginBottom: Spacing.xs,
  },
  emptyText: {
    fontSize: FontSize.sm,
    color: Colors.textMuted,
    marginBottom: Spacing.xl,
  },
  emptyAction: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    backgroundColor: Colors.primary + '15',
    paddingHorizontal: Spacing.lg,
    paddingVertical: Spacing.sm,
    borderRadius: BorderRadius.full,
  },
  emptyActionText: {
    fontSize: FontSize.sm,
    color: Colors.primary,
    fontWeight: FontWeight.semibold,
  },
});
