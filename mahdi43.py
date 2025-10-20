check_output(["netsh", "wlan", "show", "profile", f"name={ssid}", "key=clear"], text=True, encoding="utf-8", errors="ignore")
        m = re.search(r"^\s*Key Content\s*:\s*(.+)$", out, re.MULTILINE)
        pwd = m.group(1).strip() if m else None
        note = None if pwd else "Profile found but no key content (open or restricted network)."
        return WifiInfo(ssid, pwd, note)

    def _wifi_password_macos(self) -> WifiInfo:
        ssid = None
        try:
            out = subprocess.check_output(["/System/Library/PrivateFrameworks/Apple80211.framework/Versions/Current/Resources/airport", "-I"], text=True)
            m = re.search(r"^\s*SSID:\s*(.+)$", out, re.MULTILINE)
            if m:
                ssid = m.group(1).strip()
        except Exception:
            pass

        if not ssid:
            return WifiInfo(None, None, note="Could not detect SSID.")

        try:
            pwd = subprocess.check_output(
                ["security", "find-generic-password", "-D", "AirPort network password", "-a", ssid, "-gw"],
                text=True,
                stderr=subprocess.DEVNULL,
            ).strip()
            return WifiInfo(ssid, pwd or None, None if pwd else "Not found in keychain.")
        except subprocess.CalledProcessError:
            return WifiInfo(ssid, None, note="Permission denied or not found.")

    def _wifi_password_linux(self) -> WifiInfo:
        try:
            out = subprocess.check_output(["nmcli", "-t", "-f", "active,ssid", "dev", "wifi"], text=True)
            ssid = None
            for line in out.splitlines():
                if line.startswith("yes:"):
                    ssid = line.split(":", 1)[1].strip()
                    break
            if not ssid:
                return WifiInfo(None, None, note="No active Wi-Fi detected.")
        except FileNotFoundError:
            return WifiInfo(None, None, note="nmcli not installed.")
        except Exception as e:
            return WifiInfo(None, None, note=f"Error: {e}")

        try:
            out = subprocess.check_output(["nmcli", "-s", "-g", "802-11-wireless-security.psk", "connection", "show", ssid], text=True)
            pwd = out.strip() or None
            return WifiInfo(ssid, pwd, None if pwd else "No PSK stored or permission needed.")
        except subprocess.CalledProcessError:
            return WifiInfo(ssid, None, note="Cannot read PSK.")

    # --------------------------
    # Summary
    # --------------------------
    def summarize(self) -> str:
        local_ip = self.get_local_ip()
        public_ip = self.get_public_ip() or "Unavailable"
        mac = self.get_mac_address() or "Unavailable"
        wifi = self.get_wifi_password()

        result = [
            f"Operating System : {self._os}",
            f"Local IP         : {local_ip}",
            f"Public IP        : {public_ip}",
            f"MAC Address      : {mac}",
            f"Wi-Fi SSID       : {wifi.ssid or 'Unknown'}",
            f"Wi-Fi Password   : {wifi.password or 'Unavailable'}",
        ]
        if wifi.note:
            result.append(f"Note             : {wifi.note}")
        return "\n".join(result)


# --------------------------
# CLI / GUI entry points
# --------------------------
def _run_cli() -> None:
    s = SystemInfo()
    print(s.summarize())


def _run_gui() -> None:
    try:
        import tkinter as tk
    except Exception:
        print("Tkinter not available, running CLI instead.")
        _run_cli()
        return

    si = SystemInfo()

    root = tk.Tk()
    root.title("System Info Collector")

    text = tk.Text(root, width=70, height=12)
    text.pack(padx=12, pady=12)

    def refresh():
        text.delete("1.0", tk.END)
        text.insert(tk.END, si.summarize())

    tk.Button(root, text="Refresh", command=refresh).pack(pady=(0, 12))
    refresh()
    root.mainloop()


if name == "__main__":
    if "--gui" in sys.argv:
        _run_gui()
    else:
        _run_cli()
