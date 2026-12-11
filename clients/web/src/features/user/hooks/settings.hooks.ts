/** Reads for the settings pages (privacy, preferences, two-factor, connected accounts). */
import { useQuery } from "@tanstack/react-query";
import { accountSettings } from "../services/settings.service";
import { userKeys } from "../queries/keys";

export const usePrivacySettings = () =>
  useQuery({ queryKey: userKeys.privacy(), queryFn: accountSettings.privacy });

export const useBlockedProfiles = () =>
  useQuery({ queryKey: userKeys.blocked(), queryFn: accountSettings.blocked_profiles });

export const usePreferences = () =>
  useQuery({ queryKey: userKeys.preferences(), queryFn: accountSettings.preferences });

export const useTwoFactorStatus = () =>
  useQuery({ queryKey: userKeys.twoFactor(), queryFn: accountSettings.two_factor_status });

export const useConnectedProviders = () =>
  useQuery({ queryKey: userKeys.providers(), queryFn: accountSettings.connected_providers });
