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

export default function WithdrawScreen() {
  const [bankName, setBankName] = useState('');
  const [accountNumber, setAccountNumber] = useState('');
  const [accountName, setAccountName] = useState('');
  const [amount, setAmount] = useState('');
  const [wallet, setWallet] = useState<WalletBalance>({ usdt: 0, ngn: 0 });
  const [loading, setLoading] = useState(false);
  const [verifying, setVerifying] = useState(false);
  const [showBankPicker, setShowBankPicker] = useState(false);
  const banks = api.getBanks();

  useEffect(() => {
    loadWallet();
  }, []);

  const loadWallet = async () => {
    try {
      const data = await api.getWalletBalance();
      setWallet(data);
    } catch {}
  };

  // Auto-verify account when number is complete
  useEffect(() => {
    if (accountNumber.length === 10 && bankName) {
      verifyAccount();
    } else {
      setAccountName('');
    }
  }, [accountNumber, bankName]);

  const verifyAccount = async () => {
    setVerifying(true);
    try {
      const name = await api.verifyBankAccount(bankName, accountNumber);
      setAccountName(name);
    } catch {
      setAccountName('');
    } finally {
      setVerifying(false);
    }
  };

  const numAmount = parseFloat(amount) || 0;

  const handleWithdraw = async () => {
    if (!bankName) { Alert.alert('Error', 'Please select a bank'); return; }
    if (accountNumber.length !== 10) { Alert.alert('Error', 'Account number must be 10 digits'); return; }
    if (!accountName) { Alert.alert('Error', 'Account could not be verified'); return; }
    if (numAmount <= 0) { Alert.alert('Error', 'Enter a valid amount'); return; }
    if (numAmount > wallet.ngn) { Alert.alert('Error', 'Insufficient NGN balance'); return; }

    Alert.alert(
      'Confirm Withdrawal',
      `Withdraw ₦${numAmount.toLocaleString()} to ${accountName} (${bankName})?`,
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Withdraw',
          onPress: async () => {
            setLoading(true);
            try {
              const result = await api.withdrawNgn(
                { bankName, accountNumber, accountName },
                numAmount
              );
              Alert.alert(
                'Withdrawal Submitted! 🎉',
                `₦${numAmount.toLocaleString()} will be sent to your account.\n\nRef: ${result.reference}`,
                [{ text: 'Done', onPress: () => router.back() }]
              );
            } catch (error: any) {
              Alert.alert('Withdrawal Failed', error.message);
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
      <GradientHeader title="Withdraw" subtitle="Send Naira to your bank" showBack />
      <ScrollView style={styles.scroll} contentContainerStyle={styles.content} showsVerticalScrollIndicator={false} keyboardShouldPersistTaps="handled">
        {/* Balance */}
        <View style={[styles.balanceCard, Shadows.sm]}>
          <Text style={styles.balanceLabel}>Available NGN Balance</Text>
          <Text style={styles.balanceValue}>₦{wallet.ngn.toLocaleString('en-NG', { maximumFractionDigits: 0 })}</Text>
        </View>

        {/* Bank selection */}
        <Text style={styles.fieldLabel}>Select Bank</Text>
        <TouchableOpacity
          style={styles.bankSelector}
          onPress={() => setShowBankPicker(true)}
          activeOpacity={0.7}
        >
          <Ionicons name="business-outline" size={20} color={bankName ? Colors.text : Colors.textMuted} />
          <Text style={[styles.bankSelectorText, !bankName && styles.placeholder]}>
            {bankName || 'Choose your bank'}
          </Text>
          <Ionicons name="chevron-down" size={18} color={Colors.textMuted} />
        </TouchableOpacity>

        {/* Account Number */}
        <AppInput
          label="Account Number"
          icon="keypad-outline"
          placeholder="0123456789"
          value={accountNumber}
          onChangeText={text => setAccountNumber(text.replace(/[^0-9]/g, '').slice(0, 10))}
          keyboardType="number-pad"
          maxLength={10}
        />

        {/* Account Name (auto-filled) */}
        {verifying && (
          <View style={styles.verifyingRow}>
            <Ionicons name="sync-outline" size={14} color={Colors.primary} />
            <Text style={styles.verifyingText}>Verifying account...</Text>
          </View>
        )}
        {accountName && !verifying && (
          <View style={styles.accountNameCard}>
            <Ionicons name="checkmark-circle" size={18} color={Colors.success} />
            <Text style={styles.accountNameText}>{accountName}</Text>
          </View>
        )}

        {/* Amount */}
        <AppInput
          label="Amount (₦)"
          icon="cash-outline"
          placeholder="0"
          value={amount}
          onChangeText={setAmount}
          keyboardType="number-pad"
        />

        {/* Quick amounts */}
        <View style={styles.quickAmounts}>
          {['₦10,000', '₦50,000', '₦100,000', 'Max'].map(label => {
            const val = label === 'Max' ? wallet.ngn : parseInt(label.replace(/[₦,]/g, ''));
            return (
              <View key={label} style={styles.quickBtnWrap}>
                <AppButton
                  title={label}
                  variant="outline"
                  size="sm"
                  fullWidth
                  onPress={() => setAmount(String(val))}
                />
              </View>
            );
          })}
        </View>

        {/* Submit */}
        <AppButton
          title="Withdraw"
          onPress={handleWithdraw}
          loading={loading}
          disabled={numAmount <= 0 || !accountName}
          size="lg"
          icon={<Ionicons name="arrow-up-circle" size={20} color={Colors.white} />}
        />
      </ScrollView>

      {/* Bank Picker Modal */}
      <Modal visible={showBankPicker} animationType="slide" transparent>
        <View style={styles.modalOverlay}>
          <View style={styles.modalContent}>
            <View style={styles.modalHeader}>
              <Text style={styles.modalTitle}>Select Bank</Text>
              <TouchableOpacity onPress={() => setShowBankPicker(false)}>
                <Ionicons name="close" size={24} color={Colors.text} />
              </TouchableOpacity>
            </View>
            <FlatList
              data={banks}
              keyExtractor={item => item}
              renderItem={({ item }) => (
                <TouchableOpacity
                  style={[styles.bankItem, bankName === item && styles.bankItemActive]}
                  onPress={() => { setBankName(item); setShowBankPicker(false); }}
                >
                  <Text style={[styles.bankItemText, bankName === item && styles.bankItemTextActive]}>
                    {item}
                  </Text>
                  {bankName === item && <Ionicons name="checkmark" size={20} color={Colors.primary} />}
                </TouchableOpacity>
              )}
            />
          </View>
        </View>
      </Modal>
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
  bankSelector: {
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
  bankSelectorText: {
    flex: 1,
    fontSize: FontSize.md,
    color: Colors.text,
  },
  placeholder: {
    color: Colors.textMuted,
  },
  verifyingRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.sm,
    marginBottom: Spacing.lg,
    marginTop: -Spacing.sm,
  },
  verifyingText: {
    fontSize: FontSize.xs,
    color: Colors.primary,
  },
  accountNameCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: Colors.success + '12',
    borderRadius: BorderRadius.md,
    padding: Spacing.md,
    marginBottom: Spacing.lg,
    marginTop: -Spacing.sm,
    gap: Spacing.sm,
    borderWidth: 1,
    borderColor: Colors.success + '30',
  },
  accountNameText: {
    fontSize: FontSize.md,
    fontWeight: FontWeight.semibold,
    color: Colors.success,
  },
  quickAmounts: {
    flexDirection: 'row',
    gap: Spacing.sm,
    marginBottom: Spacing.xxl,
  },
  quickBtnWrap: {
    flex: 1,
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
    maxHeight: '70%',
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
  bankItem: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingVertical: Spacing.lg,
    paddingHorizontal: Spacing.xl,
    borderBottomWidth: 1,
    borderBottomColor: Colors.border + '20',
  },
  bankItemActive: {
    backgroundColor: Colors.primary + '10',
  },
  bankItemText: {
    fontSize: FontSize.md,
    color: Colors.text,
  },
  bankItemTextActive: {
    color: Colors.primary,
    fontWeight: FontWeight.semibold,
  },
});
