# Release checklist

1. Agent: Follow steps 1 through 6 of the [README setup](../README.md#setup-on-lapis) from a fresh GitHub ZIP in [Pamir Terminal](https://docs.pamir.ai/terminal). Verify the system interpreter at `/usr/bin/python3` can load Cairo without a Nix shell. Inspect the distribution and record software versions without device identifiers. Verify the suite in a clean environment. Check installed permissions and that no other watcher is active.
2. Agent: Run `./manage status` and `./manage practice` on hardware. Confirm Not now is initially selected, both axes change selection, the pad and side Select confirm, Back cancels, and dismissing the window during a press cannot connect.
3. Agent: Obtain approval for cellular data and a temporary disconnect. Confirm local recovery before testing. Check that a duplicate profile is refused without changes. Test cancellation and restoration of Wi-Fi during the prompt before trying approval.
4. Agent: Test one approved connection, a failed connection and a separately confirmed retry. Check the approved return profile, restart and offline boot. Record only outcomes, never network names or secrets.
5. Agent: Run `./manage panel` in a separate session. Verify that Settings > Web apps lists port 8764 and opens the status page without a Host rejection. Stop the server with Ctrl+C.
6. Agent: Check disabling, uninstall and a fresh install on an isolated device. Confirm unrelated profiles survive. Report failed or skipped steps as unverified before tagging a release.
