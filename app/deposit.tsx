import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity, Alert } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import * as Clipboard from 'expo-clipboard';
import QRCode from 'react-native-qrcode-svg';
import GradientHeader from '@/components/ui/GradientHeader';
import { api } from '@/services/api';
import { Colors, FontSize, FontWeight, Spacing, BorderRadius, Shadows } from '@/constants/theme';

export default function DepositScreen() {
  const [address, setAddress] = useState('');
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    loadAddress();
  }, []);

  const loadAddress = async () => {
    try {
      const addr = await api.getDepositAddress();
      setAddress(addr);
    } catch {}
  };

  const handleCopy = async () => {
    await Clipboard.setStringAsync(address);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <View style={styles.container}>
      <GradientHeader title="Deposit USDT" subtitle="Send USDT to your wallet" showBack />
      <ScrollView style={styles.scroll} contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        {/* Network info */}
        <View style={[styles.networkBadge, Shadows.sm]}>
          <Ionicons name="shield-checkmark" size={16} color={Colors.success} />
          <Text style={styles.networkText}>Network: TRON (TRC-20)</Text>
        </View>

        {/* QR Code */}
        <View style={[styles.qrCard, Shadows.md]}>
          <View style={styles.qrContainer}>
            {address ? (
              <QRCode
                value={address}
                size={200}
                backgroundColor={Colors.white}
                color={Colors.background}
              />
            ) : (
              <View style={styles.qrPlaceholder}>
                <Ionicons name="qr-code-outline" size={48} color={Colors.textMuted} />
              </View>
            )}
          </View>
          <Text style={styles.scanText}>Scan to deposit USDT</Text>
        </View>

        {/* Wallet Address */}
        <View style={styles.addressSection}>
          <Text style={styles.addressLabel}>Your USDT Wallet Address</Text>
          <TouchableOpacity onPress={handleCopy} style={[styles.addressCard, Shadows.sm]} activeOpacity={0.8}>
            <Text style={styles.addressText} numberOfLines={1} ellipsizeMode="middle">
              {address || 'Loading...'}
            </Text>
            <View style={[styles.copyBtn, copied && styles.copyBtnCopied]}>
              <Ionicons name={copied ? 'checkmark' : 'copy-outline'} size={18} color={Colors.white} />
            </View>
          </TouchableOpacity>
          {copied && <Text style={styles.copiedText}>✓ Address copied to clipboard</Text>}
        </View>

        {/* Instructions */}
        <View style={[styles.infoCard, Shadows.sm]}>
          <Text style={styles.infoTitle}>Deposit Instructions</Text>
          <InfoItem number="1" text="Copy the wallet address above or scan the QR code" />
          <InfoItem number="2" text="Send USDT (TRC-20) from your external wallet" />
          <InfoItem number="3" text="Wait for blockchain confirmation (1-3 minutes)" />
          <InfoItem number="4" text="Your balance will be updated automatically" />
        </View>

        {/* Warning */}
        <View style={styles.warningCard}>
          <Ionicons name="warning-outline" size={20} color={Colors.warning} />
          <Text style={styles.warningText}>
            Only send USDT (TRC-20) to this address. Sending other tokens may result in permanent loss.
          </Text>
        </View>
      </ScrollView>
    </View>
  );
}

function InfoItem({ number, text }: { number: string; text: string }) {
  return (
    <View style={styles.infoItem}>
      <View style={styles.infoNumber}>
        <Text style={styles.infoNumberText}>{number}</Text>
      </View>
      <Text style={styles.infoText}>{text}</Text>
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
    alignItems: 'center',
  },
  networkBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: Colors.success + '15',
    paddingHorizontal: Spacing.lg,
    paddingVertical: Spacing.sm,
    borderRadius: BorderRadius.full,
    gap: Spacing.sm,
    marginBottom: Spacing.xxl,
    borderWidth: 1,
    borderColor: Colors.success + '30',
  },
  networkText: {
    fontSize: FontSize.sm,
    color: Colors.success,
    fontWeight: FontWeight.medium,
  },
  qrCard: {
    backgroundColor: Colors.card,
    borderRadius: BorderRadius.xxl,
    padding: Spacing.xxl,
    alignItems: 'center',
    marginBottom: Spacing.xxl,
    borderWidth: 1,
    borderColor: Colors.border + '40',
    width: '100%',
  },
  qrContainer: {
    backgroundColor: Colors.white,
    padding: Spacing.lg,
    borderRadius: BorderRadius.lg,
    marginBottom: Spacing.lg,
  },
  qrPlaceholder: {
    width: 200,
    height: 200,
    justifyContent: 'center',
    alignItems: 'center',
  },
  scanText: {
    fontSize: FontSize.sm,
    color: Colors.textSecondary,
  },
  addressSection: {
    width: '100%',
    marginBottom: Spacing.xxl,
  },
  addressLabel: {
    fontSize: FontSize.sm,
    fontWeight: FontWeight.medium,
    color: Colors.textSecondary,
    marginBottom: Spacing.sm,
  },
  addressCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: Colors.card,
    borderRadius: BorderRadius.md,
    padding: Spacing.md,
    borderWidth: 1,
    borderColor: Colors.border + '40',
  },
  addressText: {
    flex: 1,
    fontSize: FontSize.sm,
    color: Colors.text,
    fontFamily: 'monospace',
    marginRight: Spacing.sm,
  },
  copyBtn: {
    width: 36,
    height: 36,
    borderRadius: BorderRadius.sm,
    backgroundColor: Colors.primary,
    justifyContent: 'center',
    alignItems: 'center',
  },
  copyBtnCopied: {
    backgroundColor: Colors.success,
  },
  copiedText: {
    fontSize: FontSize.xs,
    color: Colors.success,
    marginTop: Spacing.sm,
    textAlign: 'center',
  },
  infoCard: {
    width: '100%',
    backgroundColor: Colors.card,
    borderRadius: BorderRadius.xl,
    padding: Spacing.xl,
    marginBottom: Spacing.xl,
    borderWidth: 1,
    borderColor: Colors.border + '40',
  },
  infoTitle: {
    fontSize: FontSize.lg,
    fontWeight: FontWeight.semibold,
    color: Colors.text,
    marginBottom: Spacing.lg,
  },
  infoItem: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: Spacing.md,
  },
  infoNumber: {
    width: 28,
    height: 28,
    borderRadius: 14,
    backgroundColor: Colors.primary + '20',
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: Spacing.md,
  },
  infoNumberText: {
    fontSize: FontSize.sm,
    fontWeight: FontWeight.bold,
    color: Colors.primary,
  },
  infoText: {
    flex: 1,
    fontSize: FontSize.sm,
    color: Colors.textSecondary,
    lineHeight: 20,
  },
  warningCard: {
    width: '100%',
    flexDirection: 'row',
    backgroundColor: Colors.warning + '10',
    borderRadius: BorderRadius.md,
    padding: Spacing.lg,
    borderWidth: 1,
    borderColor: Colors.warning + '30',
    gap: Spacing.sm,
  },
  warningText: {
    flex: 1,
    fontSize: FontSize.xs,
    color: Colors.warning,
    lineHeight: 18,
  },
});
