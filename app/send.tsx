import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  Alert,
  TouchableOpacity,
  Modal,
  FlatList,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import GradientHeader from '@/components/ui/GradientHeader';
import AppButton from '@/components/ui/AppButton';
import AppInput from '@/components/ui/AppInput';
import { api, WalletBalance } from '@/services/api';
import { Colors, FontSize, FontWeight, Spacing, BorderRadius, Shadows } from '@/constants/theme';

const SUPPORTED_NETWORKS = [
  { id: 'trc20', name: 'TRON (TRC-20)', fee: 1.0, confirmTime: '1-3 min' },
  { id: 'erc20', name: 'Ethereum (ERC-20)', fee: 5.0, confirmTime: '3-5 min' },
  { id: 'bep20', name: 'BNB Chain (BEP-20)', fee: 0.5, confirmTime: '1-2 min' },
];

export default function SendScreen() {
  const [recipientAddress, setRecipientAddress] = useState('');
  const [amount, setAmount] = useState('');
  const [wallet, setWallet] = useState<WalletBalance>({ usdt: 0, ngn: 0 });
  const [loading, setLoading] = useState(false);
  const [selectedNetwork, setSelectedNetwork] = useState(SUPPORTED_NETWORKS[0]);
  const [showNetworkPicker, setShowNetworkPicker] = useState(false);

  useEffect(() => {
    loadWallet();
  }, []);

  const loadWallet = async () => {
    try {
      const data = await api.getWalletBalance();
      setWallet(data);
    } catch {}
  };

  const numAmount = parseFloat(amount) || 0;
  const networkFee = selectedNetwork.fee;
  const totalDeducted = numAmount + networkFee;
  const isValidAddress = recipientAddress.length >= 30;

  const handleSend = async () => {
    if (!recipientAddress.trim()) {
      Alert.alert('Error', 'Please enter a recipient wallet address');
      return;
    }
    if (!isValidAddress) {
      Alert.alert('Error', 'Please enter a valid wallet address (minimum 30 characters)');
      return;
    }
    if (numAmount <= 0) {
      Alert.alert('Error', 'Please enter a valid amount');
      return;
    }
    if (totalDeducted > wallet.usdt) {
      Alert.alert('Insufficient Balance', `You need ${totalDeducted.toFixed(2)} USDT (including ${networkFee} USDT network fee) but only have ${wallet.usdt.toFixed(2)} USDT`);
      return;
    }

    Alert.alert(
      'Confirm Send',
      `Send ${numAmount.toFixed(2)} USDT to:\n\n${recipientAddress.slice(0, 12)}...${recipientAddress.slice(-8)}\n\nNetwork: ${selectedNetwork.name}\nFee: ${networkFee} USDT\nTotal: ${totalDeducted.toFixed(2)} USDT`,
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Send',
          style: 'destructive',
          onPress: async () => {
            setLoading(true);
            try {
              const result = await api.sendCrypto(recipientAddress, numAmount, selectedNetwork.id);
              Alert.alert(
                'Sent Successfully! 🚀',
                `${numAmount.toFixed(2)} USDT has been sent.\n\nTx Hash: ${result.txHash}\nEstimated arrival: ${selectedNetwork.confirmTime}`,
                [{ text: 'Done', onPress: () => router.back() }]
              );
            } catch (error: any) {
              Alert.alert('Send Failed', error.message);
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
      <GradientHeader title="Send Crypto" subtitle="Transfer USDT to any wallet" showBack />
      <ScrollView
        style={styles.scroll}
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
        keyboardShouldPersistTaps="handled"
      >
        {/* Balance card */}
        <View style={[styles.balanceCard, Shadows.sm]}>
          <Text style={styles.balanceLabel}>Available USDT Balance</Text>
          <Text style={styles.balanceValue}>{wallet.usdt.toFixed(2)} USDT</Text>
        </View>

        {/* Network selector */}
        <Text style={styles.fieldLabel}>Network</Text>
        <TouchableOpacity
          style={styles.networkSelector}
          onPress={() => setShowNetworkPicker(true)}
          activeOpacity={0.7}
        >
          <View style={styles.networkIcon}>
            <Ionicons name="git-network-outline" size={18} color={Colors.primary} />
          </View>
          <View style={styles.networkInfo}>
            <Text style={styles.networkName}>{selectedNetwork.name}</Text>
            <Text style={styles.networkMeta}>
              Fee: {selectedNetwork.fee} USDT · {selectedNetwork.confirmTime}
            </Text>
          </View>
          <Ionicons name="chevron-down" size={18} color={Colors.textMuted} />
        </TouchableOpacity>

        {/* Recipient address */}
        <AppInput
          label="Recipient Wallet Address"
          icon="wallet-outline"
          placeholder="Enter wallet address..."
          value={recipientAddress}
          onChangeText={setRecipientAddress}
          autoCapitalize="none"
          autoCorrect={false}
        />

        {/* Address validation indicator */}
        {recipientAddress.length > 0 && (
          <View style={[styles.validationRow, { marginTop: -Spacing.sm, marginBottom: Spacing.lg }]}>
            <Ionicons
              name={isValidAddress ? 'checkmark-circle' : 'alert-circle'}
              size={14}
              color={isValidAddress ? Colors.success : Colors.warning}
            />
            <Text style={[styles.validationText, { color: isValidAddress ? Colors.success : Colors.warning }]}>
              {isValidAddress ? 'Valid address format' : 'Address too short'}
            </Text>
          </View>
        )}

        {/* Amount input */}
        <AppInput
          label="Amount (USDT)"
          icon="logo-usd"
          placeholder="0.00"
          value={amount}
          onChangeText={setAmount}
          keyboardType="decimal-pad"
        />

        {/* Quick amounts */}
        <View style={styles.quickAmounts}>
          {['25%', '50%', '75%', 'Max'].map(pct => {
            const factor = pct === 'Max' ? 1 : parseInt(pct) / 100;
            const maxSendable = Math.max(0, wallet.usdt - networkFee);
            return (
              <View key={pct} style={styles.quickBtnWrap}>
                <AppButton
                  title={pct}
                  variant="outline"
                  size="sm"
                  fullWidth
                  onPress={() => setAmount((maxSendable * factor).toFixed(2))}
                />
              </View>
            );
          })}
        </View>

        {/* Transaction summary */}
        {numAmount > 0 && (
          <View style={[styles.summaryCard, Shadows.sm]}>
            <Text style={styles.summaryTitle}>Transaction Summary</Text>
            <SummaryRow label="Amount" value={`${numAmount.toFixed(2)} USDT`} />
            <SummaryRow label={`Network Fee (${selectedNetwork.name.split(' ')[0]})`} value={`${networkFee.toFixed(2)} USDT`} />
            <View style={styles.divider} />
            <SummaryRow label="Total Deducted" value={`${totalDeducted.toFixed(2)} USDT`} highlight />
            {totalDeducted > wallet.usdt && (
              <View style={styles.insufficientRow}>
                <Ionicons name="warning" size={14} color={Colors.danger} />
                <Text style={styles.insufficientText}>Insufficient balance</Text>
              </View>
            )}
          </View>
        )}

        {/* Warning */}
        <View style={styles.warningCard}>
          <Ionicons name="warning-outline" size={18} color={Colors.warning} />
          <Text style={styles.warningText}>
            Always double-check the recipient address and network. Sending to the wrong address or network
            will result in permanent loss of funds.
          </Text>
        </View>

        {/* Send button */}
        <AppButton
          title="Send USDT"
          onPress={handleSend}
          loading={loading}
          disabled={numAmount <= 0 || !isValidAddress || totalDeducted > wallet.usdt}
          size="lg"
          icon={<Ionicons name="send" size={20} color={Colors.white} />}
        />
      </ScrollView>

      {/* Network Picker Modal */}
      <Modal visible={showNetworkPicker} animationType="slide" transparent>
        <View style={styles.modalOverlay}>
          <View style={styles.modalContent}>
            <View style={styles.modalHeader}>
              <Text style={styles.modalTitle}>Select Network</Text>
              <TouchableOpacity onPress={() => setShowNetworkPicker(false)}>
                <Ionicons name="close" size={24} color={Colors.text} />
              </TouchableOpacity>
            </View>
            <FlatList
              data={SUPPORTED_NETWORKS}
              keyExtractor={item => item.id}
              renderItem={({ item }) => (
                <TouchableOpacity
                  style={[styles.networkItem, selectedNetwork.id === item.id && styles.networkItemActive]}
                  onPress={() => {
                    setSelectedNetwork(item);
                    setShowNetworkPicker(false);
                  }}
                >
                  <View style={styles.networkItemLeft}>
                    <Text style={[styles.networkItemName, selectedNetwork.id === item.id && styles.networkItemNameActive]}>
                      {item.name}
                    </Text>
                    <Text style={styles.networkItemMeta}>
                      Fee: {item.fee} USDT · Est. {item.confirmTime}
                    </Text>
                  </View>
                  {selectedNetwork.id === item.id && (
                    <Ionicons name="checkmark-circle" size={22} color={Colors.primary} />
                  )}
                </TouchableOpacity>
              )}
            />
          </View>
        </View>
      </Modal>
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
  balanceCard: {
    backgroundColor: Colors.card,
    borderRadius: BorderRadius.lg,
    padding: Spacing.xl,
    marginBottom: Spacing.xxl,
    alignItems: 'center',
    borderWidth: 1,
    borderColor: Colors.border + '40',
  },
  balanceLabel: {
    fontSize: FontSize.sm,
    color: Colors.textSecondary,
    marginBottom: Spacing.xs,
  },
  balanceValue: {
    fontSize: FontSize.xxl,
    fontWeight: FontWeight.extrabold,
    color: Colors.text,
  },
  fieldLabel: {
    fontSize: FontSize.sm,
    fontWeight: FontWeight.medium,
    color: Colors.textSecondary,
    marginBottom: Spacing.sm,
  },
  networkSelector: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: Colors.surface,
    borderRadius: BorderRadius.md,
    borderWidth: 1.5,
    borderColor: Colors.border,
    paddingHorizontal: Spacing.lg,
    paddingVertical: Spacing.md + 2,
    marginBottom: Spacing.lg,
    gap: Spacing.sm,
  },
  networkIcon: {
    width: 36,
    height: 36,
    borderRadius: BorderRadius.sm,
    backgroundColor: Colors.primary + '15',
    justifyContent: 'center',
    alignItems: 'center',
  },
  networkInfo: {
    flex: 1,
  },
  networkName: {
    fontSize: FontSize.md,
    fontWeight: FontWeight.medium,
    color: Colors.text,
  },
  networkMeta: {
    fontSize: FontSize.xs,
    color: Colors.textMuted,
    marginTop: 2,
  },
  validationRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.xs,
  },
  validationText: {
    fontSize: FontSize.xs,
    fontWeight: FontWeight.medium,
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
    color: Colors.accent,
  },
  divider: {
    height: 1,
    backgroundColor: Colors.border + '40',
    marginVertical: Spacing.md,
  },
  insufficientRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.xs,
    marginTop: Spacing.sm,
  },
  insufficientText: {
    fontSize: FontSize.xs,
    fontWeight: FontWeight.medium,
    color: Colors.danger,
  },
  warningCard: {
    flexDirection: 'row',
    backgroundColor: Colors.warning + '10',
    borderRadius: BorderRadius.md,
    padding: Spacing.lg,
    borderWidth: 1,
    borderColor: Colors.warning + '30',
    gap: Spacing.sm,
    marginBottom: Spacing.xxl,
  },
  warningText: {
    flex: 1,
    fontSize: FontSize.xs,
    color: Colors.warning,
    lineHeight: 18,
  },
  modalOverlay: {
    flex: 1,
    backgroundColor: Colors.overlay,
    justifyContent: 'flex-end',
  },
  modalContent: {
    backgroundColor: Colors.surface,
    borderTopLeftRadius: BorderRadius.xxl,
    borderTopRightRadius: BorderRadius.xxl,
    maxHeight: '60%',
    paddingBottom: Spacing.xxxl,
  },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: Spacing.xl,
    borderBottomWidth: 1,
    borderBottomColor: Colors.border + '40',
  },
  modalTitle: {
    fontSize: FontSize.lg,
    fontWeight: FontWeight.semibold,
    color: Colors.text,
  },
  networkItem: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingVertical: Spacing.lg,
    paddingHorizontal: Spacing.xl,
    borderBottomWidth: 1,
    borderBottomColor: Colors.border + '20',
  },
  networkItemActive: {
    backgroundColor: Colors.primary + '10',
  },
  networkItemLeft: {
    flex: 1,
  },
  networkItemName: {
    fontSize: FontSize.md,
    fontWeight: FontWeight.medium,
    color: Colors.text,
  },
  networkItemNameActive: {
    color: Colors.primary,
    fontWeight: FontWeight.semibold,
  },
  networkItemMeta: {
    fontSize: FontSize.xs,
    color: Colors.textMuted,
    marginTop: 4,
  },
});
