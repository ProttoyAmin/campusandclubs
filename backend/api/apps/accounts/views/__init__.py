"""Accounts views, by audience (same split as urls/):

    auth/       signing in and out, sign up, codes, password reset, providers
    account/    the signed-in user's own account (accounts/me/...)
    discovery/  other users

Views only parse input, call one service method and serialize the result.
"""
