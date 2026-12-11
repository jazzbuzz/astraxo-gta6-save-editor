#!/usr/bin/env python3
import argparse
import ipaddress
import json
import os
import socket
import time
import sqlite3
import struct
import sys
import threading
from contextlib import closing
from pathlib import Path
from poc.dt_layout import root_manifest, existing_payload

from poc.dt_metadata import sync_other_metadata, sync_upload_metadata, validate_payload
from poc.dt_pair import save_prefix
from poc.dt_ppr_client import derive_with_oracle
from poc.dt_psk_client import derive_keys, recv_exact, recv_record, send_record


class Tee:
    """Everything printed goes to the log file (DT_LOG: appended, the time on each line) and to `out`, the engine's pipe
    (sys.stdout when the Tee is made: the editor's pipe guard). When that pipe is gone (the engine ended) the helper
    stops at once (exit 4) instead of failing in whichever thread printed. The pipe text is unchanged."""

    def __init__(self, path):
        self.out = sys.stdout
        self.lock = threading.Lock()
        self.line_start = True
        try:
            self.stream = open(path, "a", buffering=1, encoding="utf-8", errors="replace")
            lead = "\n" if self.stream.tell() else ""     # a retry appends below the run before it
            self.stream.write(f"{lead}--- {time.strftime('%Y-%m-%d %H:%M:%S')} dt_source pid={os.getpid()} ppid={os.getppid()} ---\n")
        except (OSError, ValueError):
            self.stream = None
        hooks = getattr(self.out, "on_close", None)
        if isinstance(hooks, list):     # the editor's guard stops this helper itself: the log says why first
            hooks.append(self.pipe_closed)

    def to_file(self, data):
        """Best effort: a log file that cannot be written never stops a transfer."""
        if self.stream is None or not data:
            return
        try:
            with self.lock:
                now = time.time()
                mark = time.strftime("%H:%M:%S", time.localtime(now)) + ".%03d " % (now % 1 * 1000)
                parts = []
                for part in data.splitlines(keepends=True):
                    parts.append(mark + part if self.line_start else part)
                    self.line_start = part.endswith("\n")
                self.stream.write("".join(parts))
        except (OSError, ValueError):
            pass

    def pipe_closed(self, exc):
        self.to_file(("" if self.line_start else "\n") + f"[dt] engine pipe closed ({exc}); stopping\n")
        try:
            self.stream.flush()
        except (AttributeError, OSError, ValueError):
            pass

    def write(self, data):
        self.to_file(data)
        try:
            self.out.write(data)
        except UnicodeError:
            raise
        except (OSError, ValueError) as exc:
            self.pipe_closed(exc)
            os._exit(4)
        return len(data)

    def flush(self):
        try:
            if self.stream is not None:
                self.stream.flush()
        except (OSError, ValueError):
            pass
        try:
            self.out.flush()
        except UnicodeError:
            raise
        except (OSError, ValueError) as exc:
            self.pipe_closed(exc)
            os._exit(4)


COMMAND_STATE = {"lock": threading.Lock(), "active": False, "sequence": 0}
POWER_EVENT = threading.Event()


def submit_packet(plaintext):
    with COMMAND_STATE["lock"]:
        if not COMMAND_STATE["active"]:
            print("[dt] no active command session")
            return
        sequence = COMMAND_STATE["sequence"]
        send_record(
            COMMAND_STATE["sock"],
            COMMAND_STATE["key"],
            COMMAND_STATE["nonce"],
            sequence,
            plaintext,
        )
        COMMAND_STATE["sequence"] += 1
        print(f"[dt] submitted {len(plaintext)} bytes; next sequence {sequence + 1}")


def send_command_record(sock, key, nonce, sequence, plaintext):
    with COMMAND_STATE["lock"]:
        send_record(sock, key, nonce, sequence, plaintext)
        COMMAND_STATE["sequence"] = sequence + 1


def interactive_console():
    while True:
        try:
            line = input("[dt] ").strip()
        except EOFError:
            if os.environ.get("DT_EXIT_ON_EOF") == "1":
                os._exit(0)
            return
        if line == "status":
            print(f"[dt] active={COMMAND_STATE['active']} next_sequence={COMMAND_STATE['sequence']} sub={COMMAND_STATE.get('sub')}")
        elif line == "metadata":
            print(f"[dt] using {METADATA_PATH}")
        elif line == "klog":
            path = Path("klog.txt")
            if path.exists():
                lines = [x for x in path.read_text(errors="replace").splitlines() if "DATA TRANSFER" in x]
                for entry in lines[-40:]:
                    print(entry)
        elif line == "power":
            POWER_EVENT.set()
            print("[dt] power-button simulation signalled")
        elif line.startswith("submit "):
            try:
                submit_packet(bytes.fromhex(line.split(maxsplit=1)[1]))
            except ValueError as exc:
                print(f"[dt] invalid hex: {exc}")
        elif line.startswith("respond "):
            try:
                parts = line.split()
                cmd = int(parts[1], 0)
                result = int(parts[2], 0)
                body = bytes.fromhex(parts[3]) if len(parts) > 3 else b""
                version = int(parts[4], 0) if len(parts) > 4 else 0x130
                sub = int(parts[5], 0) if len(parts) > 5 else COMMAND_STATE.get("sub", 2)
                submit_packet(struct.pack("<BBHIQ", cmd, sub, version, result, len(body)) + body)
            except (ValueError, IndexError) as exc:
                print(f"[dt] usage: respond <cmd> <result> [body hex] [version] ({exc})")
        elif line in ("quit", "exit"):
            os._exit(0)
        elif line:
            print("[dt] commands: status, metadata, klog, power, submit <hex>, respond <cmd> <result> [body] [version], quit")


def configured_host_name():
    value = os.environ.get("DT_HOST_NAME", "GarlicTransfer").strip()
    try:
        encoded = value.encode("ascii")
    except UnicodeEncodeError as exc:
        raise ValueError("upload display name must contain only printable ASCII characters") from exc
    if not 1 <= len(encoded) <= 32 or any(byte < 0x20 or byte == 0x7F for byte in encoded):
        raise ValueError("upload display name must be 1-32 printable ASCII characters")
    return encoded


HOST_ID = b"020000000001"
HOST_NAME = configured_host_name()
SYSTEM_VERSION = os.environ.get("DT_SYSTEM_VERSION", "14200007").encode()
METADATA_PATH = os.environ.get("DT_METADATA", "poc/dt-crypto/metadata-125-only137.db")
# The address we tell the console to fetch save data from.  This must be THIS
# PC's address on the console's network, so it is detected from the discovery
# packet that arrives (see discovery_server) unless it is pinned with
# --advertise-address / DT_ADVERTISE.  The literal below is only a last-resort
# fallback for a machine with no usable route.
DATA_ADDRESS = bytes.fromhex("00000000000000000000ffffc0a8006f")
ADDRESS_PINNED = False
COMMAND_PORT = int(os.environ.get("DT_PORT", "1004"))
DATA_PORT = int(os.environ.get("DT_DATA_PORT", str(COMMAND_PORT + 1)))


def local_ipv4_toward(peer):
    """The local IPv4 the OS would use to reach `peer` ('' if it cannot tell)."""
    try:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            probe.connect((peer, 9))
            return probe.getsockname()[0]
        finally:
            probe.close()
    except OSError:
        return ""


def ipv4_mapped(ip):
    """An IPv4 string -> the 16-byte IPv4-mapped form the DDP host-address uses."""
    try:
        return ipaddress.IPv6Address(f"::ffff:{ip}").packed
    except (ValueError, ipaddress.AddressValueError):
        return None


def packed_address(text):
    """Accept an IPv4 or IPv6 literal and return the 16 bytes DDP expects."""
    addr = ipaddress.ip_address(text)
    if addr.version == 4:
        return ipaddress.IPv6Address(f"::ffff:{addr}").packed
    return addr.packed


# Every session (the command connection and each data connection) gets its keys from the oracle (the editor's key relay),
# whatever the socket's family: a PS5 that asks for its data over IPv6 (see power_reply_kind) encrypts that channel with
# those keys too; the fixed local key failed there (InvalidTag, then CE-112069-9 on the PS5 after about 45 s). As in
# GarlicTransfer 0.4.6-beta (commit c6607e6, GPL-3.0), the fixed local key is used only with --ipv6 (LOCAL_PSK, set in
# main), a research mode the editor never starts.
LOCAL_PSK = False


def derive_session(sock, oracle_host, oracle_port, client_value, server_value):
    if LOCAL_PSK:
        return derive_keys(client_value, server_value)
    return derive_with_oracle(oracle_host, oracle_port, client_value, server_value)


LAST_SEARCH = [None, 0.0]           # (address, monotonic time) of the console's latest SRCH
BUSY = threading.Event()            # set while a command connection is being served


def srch_response():
    return (
        b"HTTP/1.1 200 Ok\n"
        b"host-id:" + HOST_ID + b"\n"
        b"host-request-port:" + str(COMMAND_PORT).encode() + b"\n"
        b"device-discovery-protocol-version:00030010\n"
        b"host-type:PS5\n"
        b"host-name:" + HOST_NAME + b"\n"
        b"system-version:" + SYSTEM_VERSION + b"\n"
    )


def advertise(sock, console_ip):
    """Keep answering without waiting for a SRCH.

    On Wi-Fi (seen on macOS) the console's broadcast SRCH often does not
    arrive, in part or at all, and the console only lists a host whose
    answers keep coming.  So: once a SRCH has shown the console's port, repeat
    the answer to it every second; before that, send the answer to every port
    the console could be searching from.
    """
    rounds = 0
    while True:
        time.sleep(1.0)
        if BUSY.is_set():
            continue
        address, seen = LAST_SEARCH
        try:
            if address and address[0] == console_ip and time.monotonic() - seen < 60:
                sock.sendto(srch_response(), address)
                continue
            rounds += 1
            if rounds % 2:
                continue
            response = srch_response()
            for port in range(49152, 65536):
                sock.sendto(response, (console_ip, port))
                if port % 512 == 0:
                    time.sleep(0.002)
        except OSError as exc:
            if rounds % 30 == 1:
                print(f"[ddp] advertise: {exc}", flush=True)


def discovery_server(port, ipv6=False):
    global DATA_ADDRESS
    family = socket.AF_INET6 if ipv6 else socket.AF_INET
    sock = socket.socket(family, socket.SOCK_DGRAM)
    if sys.platform == "win32":    # Windows: this helper alone owns the port; a second one gets WinError 10048
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    elif sys.platform != "darwin":   # macOS: plain bind, the state every Mac send-back was verified in
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.bind(("::" if ipv6 else "0.0.0.0", port))
    except OSError as exc:         # without discovery the PS5 never finds this PC: stop instead of holding 1004/1005
        print(f"[ddp] UDP {port} is in use: {exc}", flush=True)
        os._exit(5)
    print(f"[ddp] listening on UDP {port}", flush=True)
    console_ip = os.environ.get("DT_CONSOLE_IP", "")
    if console_ip and not ipv6:
        threading.Thread(target=advertise, args=(sock, console_ip), daemon=True).start()
    while True:
        data, address = sock.recvfrom(4096)
        command = data.split(b" ", 1)[0]
        print(f"[ddp] {address[0]}: {command.decode(errors='replace')}", flush=True)
        if command not in (b"SRCH", b"LAUNCH4"):
            continue
        # Advertise the interface this console actually reaches us on.  The
        # LAUNCH4 host-address (and the device-info body) is where the console
        # will open its data connection, so a stale or foreign address makes
        # discovery look fine and the transfer die immediately afterwards.
        if not ADDRESS_PINNED and not ipv6:
            detected = local_ipv4_toward(address[0])
            mapped = ipv4_mapped(detected) if detected else None
            if mapped and mapped != DATA_ADDRESS:
                DATA_ADDRESS = mapped
                print(f"[ddp] advertising data address {detected} (route toward "
                      f"{address[0]}), data port {DATA_PORT}", flush=True)
        if command == b"SRCH":
            response = srch_response()
            LAST_SEARCH[:] = [address, time.monotonic()]
        else:
            response = (
                b"HTTP/1.1 200 Ok\n"
                b"host-id:" + HOST_ID + b"\n"
                b"host-request-port:" + str(COMMAND_PORT).encode() + b"\n"
                b"device-discovery-protocol-version:00030010\n"
                b"host-network:0\n"
                b"host-address:" + DATA_ADDRESS.hex().encode() + b"\n"
            )
        sock.sendto(response, address)


def power_reply_kind(body):
    """The console-info reply a power request (0x91/0x93, an 88-byte body) gets, decided from the request alone:
    "extended" (the newer layout; the PS5 then opens its data connection over IPv6, to this PC's link-local address)
    only when the PS5 asks for it: hardware 3 (u32 LE at bytes 44-47) AND 01 00 00 00 at bytes 52-55. Every other
    request gets "original", byte for byte the reply of 0.3.1: other hardware, and a hardware-3 PS5 that sends
    00 00 00 00 there (such as the editor owner's own PS5, in every power request logged so far, all of them sent over
    IPv4). Nothing else counts: not DT_PS5_PRO, not the per-console "PS5 Pro mode" switch of 0.3.1
    (engine/test_ps5pro.py replays every power request logged on the PC it runs on)."""
    if len(body) == 88 and struct.unpack_from("<I", body, 44)[0] == 3 and bytes(body[52:56]) == b"\x01\x00\x00\x00":
        return "extended"
    return "original"


def console_info(hardware, product_code, np_env, version_a, version_b, data_address=None, extended=False):
    body = bytearray(72)
    body[:6] = bytes.fromhex(HOST_ID.decode())
    body[6] = 1
    struct.pack_into("<I", body, 8, hardware)
    struct.pack_into("<I", body, 12, product_code)
    struct.pack_into("<H", body, 18, 1)
    body[20:20 + len(np_env)] = np_env
    struct.pack_into("<I", body, 32, version_a)
    address = data_address if data_address is not None else DATA_ADDRESS
    if len(address) != 16:
        raise ValueError("data address must contain 16 bytes")
    if extended:
        struct.pack_into("<H", body, 16, 0)
        struct.pack_into("<I", body, 40, version_a)
        struct.pack_into("<I", body, 48, 1)
        struct.pack_into("<I", body, 52, version_b)
        body[56:72] = address
    else:
        struct.pack_into("<H", body, 16, 1)
        struct.pack_into("<I", body, 40, 1)
        struct.pack_into("<I", body, 44, version_b)
        body[48:64] = address
    return bytes(body)


def recv_body(sock, key, nonce_prefix, sequence, size):
    body = bytearray()
    while len(body) < size:
        chunk = recv_record(sock, key, nonce_prefix, sequence)
        if not chunk:
            raise ValueError("empty body chunk")
        body.extend(chunk)
        sequence += 1
    return bytes(body), sequence


# GTA6 Save Editor 0.3.2 (item paid-by-content): an upload the editor lets through free (no save held) may send only the
# PS5's own files of that download. The editor passes their SHA-256 by PS5 path in DT_EXPECT_SHA256. Every file of the
# save the PS5 asks for is then read once and checked, and sent from that same copy: when one is not the PS5's own (it
# changed after Upload was pressed, or it is another file), nothing of that save is sent; the helper prints a [guard] line
# naming the file and ends that data connection. Without DT_EXPECT_SHA256 (an edited save, the owner's copy, other tools)
# nothing is checked and the files go as before.
class CheckedFile:
    """A payload read and checked by own_files: streamed from that copy, never read from the disk again."""

    def __init__(self, data):
        self.data = data

    def open(self, mode="rb"):
        import io
        return io.BytesIO(self.data)


def own_files(assets):
    """`assets` [(manifest entry, path)] as they are when no check is asked (DT_EXPECT_SHA256 not set); else each payload as a
    CheckedFile, every one byte for byte the PS5's own file for its path. Any other file: a [guard] line, then ValueError."""
    text = os.environ.get("DT_EXPECT_SHA256")
    if text is None:
        return assets
    import hashlib
    import re
    try:
        expect = json.loads(text)
    except ValueError:
        expect = None
    checked = []
    for entry, path in assets:
        source = str(entry.get("path", ""))
        name = re.sub(r"[^\w.-]", "_", source.rsplit("/", 1)[-1])[:80] or "?"
        want = expect.get(source) if isinstance(expect, dict) else None
        data, why = b"", None
        if not isinstance(want, str):
            why = "not one of the PS5's own files"
        else:
            try:
                data = path.read_bytes()
                if hashlib.sha256(data).hexdigest() != want.lower() or len(data) != int(entry["size"]):
                    why = "changed after Upload was pressed"
            except (OSError, ValueError, KeyError, TypeError) as exc:
                why = f"cannot be read ({type(exc).__name__})"
        if why:
            print(f"[guard] not sent: {name} ({why})", flush=True)
            raise ValueError(f"{name} was not sent: {why}")
        checked.append((entry, CheckedFile(data)))
    return checked


def send_save_chunks(sock, key, nonce, sequence, file_type, file_id):
    """Stream selected save files."""
    root = Path(os.environ.get("DT_ASSETS", "poc/dt-crypto/extracted"))
    manifest_path = Path(os.environ.get("DT_MANIFEST", str(root_manifest(root))))
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    save = manifest.get(str(file_id), {})
    source_id = int(save.get("source_id", file_id))
    entries = save.get("files", []) if file_type in (2, 3) else []
    assets = []
    for entry in entries:
        path = existing_payload(root, source_id, entry)
        assets.append((entry, path))
    if assets and all(path is not None for _, path in assets):
        for entry, path in assets:
            validate_payload(path, file_id, entry)
        if os.environ.get("DT_UPLOAD_KIND") == "other":
            sync_other_metadata(os.environ.get("DT_METADATA", METADATA_PATH), file_id, manifest)
        else:
            sync_upload_metadata(os.environ.get("DT_METADATA", METADATA_PATH), file_id, manifest)
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
        assets = own_files(assets)      # 0.3.2: a free upload sends only the PS5's own files (DT_EXPECT_SHA256)
        for entry, path in assets:
            print(f"[data] GFP5 id={file_id} type={file_type} path={entry['path']} size={entry['size']}", flush=True)
            send_record(sock, key, nonce, sequence, bytes.fromhex(entry["header"]))
            sequence += 1
            if file_type == 2:
                sent = 0
                try:
                    with path.open("rb") as stream:
                        while chunk := stream.read(0x200000):
                            send_record(sock, key, nonce, sequence, chunk)
                            sequence += 1
                            sent += len(chunk)
                            print(f"[data] GFP5 chunk id={file_id} offset={sent} bytes={len(chunk)}", flush=True)
                    print(f"[data] GFP5 file complete id={file_id} bytes={sent}", flush=True)
                except Exception as exc:
                    print(f"[data] GFP5 stream error id={file_id} offset={sent} error={exc}", flush=True)
                    raise
        final_header = bytes.fromhex(save["final_header"])
    else:
        print(f"[data] GFP5 id={file_id} type={file_type} noent", flush=True)
        final_header = bytearray(1304)
        struct.pack_into("<I", final_header, 0, 0x35504647)
        struct.pack_into("<I", final_header, 4, file_id)
        final_header[274] = 1
        final_header = bytes(final_header)
    send_record(sock, key, nonce, sequence, final_header)
    print(f"[data] GFP5 final header id={file_id} bytes={len(final_header)}", flush=True)
    return sequence + 1


def user_registry_value(body):
    user_id, key, value_type, _, size = struct.unpack("<IIIIQ", body)
    value = b""
    if key == 0x101 and value_type == 1:
        with closing(sqlite3.connect(METADATA_PATH)) as db:
            row = db.execute("SELECT login_id FROM user_info_tbl WHERE user_id = ?", (user_id,)).fetchone()
        if row and row[0]:
            value = row[0].encode() + b"\0"
    if not value:
        print(f"[data] no registry value for user={user_id:#x} key={key:#x} type={value_type}", flush=True)
    return value[:size].ljust(size, b"\0")


def cache_pairing_prefix(body):
    destination = os.environ.get("DT_PAIRING_PREFIX")
    if not destination:
        return
    if len(body) != 88:
        raise ValueError("cannot cache a pairing prefix from a malformed power request")
    expected_host = os.environ.get("DT_EXPECTED_HOST_ID", "").lower()
    observed_host = body[32:38].hex()
    if observed_host != expected_host:
        raise ValueError("power request console ID does not match the selected console")
    save_prefix(bytes(body[:32]), destination)
    print("[pairing] cached console approval for future metadata downloads", flush=True)


def local_link_local(sock):
    """Pick the link-local IPv6 address on the command connection's adapter. Every failure is a ValueError, which
    serve_command puts in its [compat] line: "no_ipv6: ..." when that adapter has no such address, "no_adapters: ..."
    when this PC's adapters cannot be read (psutil missing, as in a run from source without requirements.txt, or the
    system refused). GTA6 Save Editor 0.3.2 review: an ImportError from here ended the helper before it replied."""
    local = ipaddress.ip_address(sock.getsockname()[0].split("%")[0])
    local = getattr(local, "ipv4_mapped", None) or local
    try:
        import psutil
        matches = []
        for name, addresses in psutil.net_if_addrs().items():
            ips = [ipaddress.ip_address(a.address.split("%")[0])
                   for a in addresses if a.family in (socket.AF_INET, socket.AF_INET6)]
            if local not in ips:
                continue
            matches = sorted({a for a in ips if a.version == 6 and a.is_link_local}, key=int)
            break
    except Exception as exc:
        raise ValueError(f"no_adapters: this PC's network adapters cannot be read ({type(exc).__name__})") from exc
    if not matches:
        raise ValueError("no_ipv6: the network adapter this PC uses for the PS5 has no IPv6 address")
    return matches[0].packed


# GTA6 Save Editor 0.9.2 (the owner: "let it be automation"): a PS5 that asks for IPv6 can be told three addresses of this PC:
# its link-local IPv6 one, its global IPv6 one, or its IPv4 one (in the original reply). Which of them the PS5 reaches depends
# on the PS5 and on the home network, so the helper goes through them by itself: a try is over when the PS5 leaves without
# having come for the data, or DATA_WAIT seconds after the reply (twice that for IPv4 and for the way that worked the last
# time), and its next try gets the next way. A data connection keeps the way for the rest of the upload, and the editor
# remembers it for this PS5 (DT_DATA_WAY: tried first).
DATA_WAIT = float(os.environ.get("DT_DATA_WAIT") or 20)
DATA_TRY = {"way": None, "failed": [], "reply": 0, "waiting": False, "stalled": False}


def data_ways(sock):
    """{way: the 16 packed bytes the reply names}: what the network adapter of this command connection has now."""
    own = ipaddress.ip_address(sock.getsockname()[0].split("%")[0])
    own = getattr(own, "ipv4_mapped", None) or own
    ways = {"ipv4": packed_address(str(own)) if own.version == 4 and not ADDRESS_PINNED else DATA_ADDRESS}
    try:
        ways["link-local"] = local_link_local(sock)
        import psutil
        for addresses in psutil.net_if_addrs().values():
            ips = [ipaddress.ip_address(a.address.split("%")[0])
                   for a in addresses if a.family in (socket.AF_INET, socket.AF_INET6)]
            if own in ips:
                world = sorted((a for a in ips if a.version == 6 and a in ipaddress.ip_network("2000::/3")), key=int)
                if world:
                    ways["global"] = world[0].packed
                break
    except Exception:       # no IPv6 address there, or the adapters cannot be read: what is in `ways` by now is what there is
        pass
    return ways


def pick_way(sock, cmd):
    """(way, address) of this reply. Only a new start of the PS5 (0x91) moves on, and only when it never came for the data."""
    ways = data_ways(sock)
    if cmd == 0x91 and DATA_TRY["waiting"] and DATA_TRY["way"] not in DATA_TRY["failed"]:
        DATA_TRY["failed"].append(DATA_TRY["way"])
    order = [os.environ.get("DT_DATA_WAY"), "link-local", *(("ipv4", "global") if DATA_TRY["stalled"] else ("global", "ipv4"))]
    order = [w for w in dict.fromkeys(order) if w in ways]
    left = [w for w in order if w not in DATA_TRY["failed"]]
    if not left:            # every way failed once: from the start again
        DATA_TRY.update(way=None, failed=[])
        left = order
    way = DATA_TRY["way"] = DATA_TRY["way"] if DATA_TRY["way"] in left else left[0]
    print(f"[compat] way {way} (this PC has {', '.join(sorted(ways))})", flush=True)
    return way, ways[way]


def watch_data(sock):
    """After a reply to a PS5 that asked for IPv6: without a data connection in time this try ends, so the PS5 can start again."""
    DATA_TRY["reply"] += 1
    DATA_TRY["waiting"] = True
    reply = DATA_TRY["reply"]
    wait = DATA_WAIT * (2 if DATA_TRY["way"] in ("ipv4", os.environ.get("DT_DATA_WAY")) else 1)

    def over():
        if DATA_TRY["waiting"] and DATA_TRY["reply"] == reply and sock.fileno() != -1:      # -1: the PS5 left by itself
            DATA_TRY["stalled"] = True
            print(f"[compat] no data connection {wait:g} s after the reply: this try ends", flush=True)
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
    timer = threading.Timer(wait, over)
    timer.daemon = True
    timer.start()


def refuse_other_console(body):
    """0.9.1: a PS5 other than the chosen one is refused before its answer is picked and the [compat] line is printed.
    cache_pairing_prefix has the same rule, but comes after both."""
    if (os.environ.get("DT_PAIRING_PREFIX")
            and body[32:38].hex() != os.environ.get("DT_EXPECTED_HOST_ID", "").lower()):
        raise ValueError("power request console ID does not match the selected console")


def serve_command(sock, oracle_host, oracle_port, prepare_ipv6=None):
    server_value = os.urandom(16)
    sock.sendall(server_value + bytes(48))
    client_value = recv_exact(sock, 64)[:16]
    recv_key, send_key, recv_nonce, send_nonce = derive_session(
        sock, oracle_host, oracle_port, client_value, server_value
    )
    COMMAND_STATE.update(sock=sock, key=send_key, nonce=send_nonce, active=True, sequence=0)
    completion = recv_record(sock, recv_key, recv_nonce, 0)
    print(f"[ae] completion: {completion.hex()}", flush=True)
    recv_sequence = 1
    send_sequence = 0
    while True:
        header = recv_record(sock, recv_key, recv_nonce, recv_sequence)
        recv_sequence += 1
        cmd, sub, version, flags, size = struct.unpack("<BBHIQ", header)
        COMMAND_STATE["sub"] = sub
        print(f"[cmd] {cmd:#x} sub={sub} version={version:#x} body={size}", flush=True)
        body = b""
        if size and not (cmd == 0x92 and size == 4000000):
            body = recv_record(sock, recv_key, recv_nonce, recv_sequence)
            recv_sequence += 1
            print(f"[cmd] body: {body.hex()}", flush=True)
        if cmd in (0x91, 0x93):
            if len(body) != 88:
                raise ValueError("invalid power request length")
            hardware = struct.unpack_from("<I", body, 44)[0]
            product_code = struct.unpack_from("<I", body, 48)[0]
            version_a = struct.unpack_from("<I", body, 76)[0]
            version_b = struct.unpack_from("<I", body, 84)[0]
            if cmd == 0x91:
                refuse_other_console(body)      # 0.9.1: before anything is said or noted about it
            kind = power_reply_kind(body)
            extended = kind == "extended"
            # One [compat] line per power request (the editor shows it in Show details): which reply, and whether the
            # data comes over IPv4 or IPv6. Never an address or an ID in it.
            asked = extended
            if asked:                       # 0.9.2: over IPv6 or IPv4, whichever this PC has and has not failed yet
                way, address = pick_way(sock, cmd)
                extended = way != "ipv4"
                kind = "extended" if extended else "original"
            else:
                address = DATA_ADDRESS
            if extended:
                if prepare_ipv6 is None:
                    raise ValueError("IPv6 data listener was not configured")
                prepare_ipv6()
            family = "IPv4" if ipaddress.IPv6Address(bytes(address)).ipv4_mapped else "IPv6"
            print(f"[compat] power request {cmd:#x}: {kind} reply, data over {family}"
                  f"{' (it asked for IPv6)' if asked and not extended else ''}", flush=True)
            response_body = console_info(
                hardware, product_code, body[56:73], version_a, version_b,
                data_address=address, extended=extended,
            )
            result = 0
            if cmd == 0x91:
                cache_pairing_prefix(body)
                waiting = struct.pack("<BBHIQ", cmd, sub, version, 33, 0)
                send_command_record(sock, send_key, send_nonce, send_sequence, waiting)
                send_sequence += 1
                POWER_EVENT.clear()
                print("[power] type 'power' to simulate the source console power button", flush=True)
                if os.environ.get("DT_AUTO_POWER") == "1":
                    def signal_power():
                        POWER_EVENT.set()
                        print("[dt] power-button simulation signalled", flush=True)
                    threading.Timer(1.0, signal_power).start()
                if not POWER_EVENT.wait(310):
                    raise TimeoutError("power-button simulation timed out")
            if asked:
                watch_data(sock)
        elif cmd == 0x92:
            response_body = body
            result = 0
        elif cmd == 0xA1:
            response_body = b""
            result = 0
        elif cmd == 0x94:
            response_body = b""
            result = 0
        elif cmd in (0xB0, 0xB1, 0xB3, 0xB4):
            response_body = b""
            result = 0
        else:
            response_body = b""
            result = 2
        response = struct.pack("<BBHIQ", cmd, sub, version, result, len(response_body))
        print(f"[cmd] response cmd={cmd:#x} result={result} body={len(response_body)} seq={send_sequence}", flush=True)
        send_command_record(sock, send_key, send_nonce, send_sequence, response)
        send_sequence += 1
        for offset in range(0, len(response_body), 0x200000):
            print(f"[cmd] response body offset={offset} seq={send_sequence}", flush=True)
            send_command_record(sock, send_key, send_nonce, send_sequence, response_body[offset:offset + 0x200000])
            send_sequence += 1
        if cmd == 0xA1:
            send_command_record(sock, send_key, send_nonce, send_sequence, struct.pack("<I", 1000))
            send_sequence += 1
        print(f"[cmd] response complete cmd={cmd:#x}", flush=True)
        if cmd == 0x92:
            break
        if cmd not in (0x91, 0x93, 0xA1, 0xB3):
            break
    COMMAND_STATE["active"] = False


def data_server(listener, oracle_host, oracle_port):
    while True:
        client, address = listener.accept()
        print(f"[data] connection from {address}", flush=True)
        DATA_TRY["waiting"] = False     # 0.9.2: the PS5 came for the data, so the way it got is a good one
        with client:
            try:
                serve_data(client, oracle_host, oracle_port)
            except Exception as exc:
                print(f"[data] connection ended: {type(exc).__name__}: {exc}", flush=True)


def serve_data(client, oracle_host, oracle_port):
    client.settimeout(310)
    client_value = recv_exact(client, 64)[:16]
    server_value = os.urandom(16)
    client.sendall(server_value + bytes(48))
    recv_key, send_key, recv_nonce, send_nonce = derive_session(
        client, oracle_host, oracle_port, client_value, server_value
    )
    completion = recv_record(client, recv_key, recv_nonce, 0)
    print(f"[data] completion: {completion.hex()}", flush=True)
    sequence = 1
    send_sequence = 0
    while True:
        try:
            header = recv_record(client, recv_key, recv_nonce, sequence)
        except EOFError as exc:
            print(f"[data] session ended: {exc}", flush=True)
            break
        sequence += 1
        cmd, sub, version, flags, size = struct.unpack("<BBHIQ", header)
        print(f"[data] cmd={cmd:#x} sub={sub} version={version:#x} body={size}", flush=True)
        if cmd == 0x92:
            response = struct.pack("<BBHIQ", cmd, sub, version, 0, size)
            send_record(client, send_key, send_nonce, send_sequence, response)
            send_sequence += 1
            remaining = size
            while remaining:
                chunk = recv_record(client, recv_key, recv_nonce, sequence)
                send_record(client, send_key, send_nonce, send_sequence, chunk)
                send_sequence += 1
                remaining -= len(chunk)
            break
        body = b""
        if size and cmd != 0x92:
            body, sequence = recv_body(client, recv_key, recv_nonce, sequence, size)
            print(f"[data] body ({len(body)} bytes): {body.hex()}", flush=True)
        if cmd == 0xA0:
            for result in (0x23, 0x23, 0x23, 0x23, 0x23, 0x23, 0):
                response = struct.pack("<BBHIQ", cmd, sub, version, result, 0)
                send_record(client, send_key, send_nonce, send_sequence, response)
                send_sequence += 1
        elif cmd == 0xB2:
            file_type = struct.unpack_from("<I", body, 0)[0]
            if file_type == 1:
                metadata = Path(METADATA_PATH).read_bytes()
                response = struct.pack("<BBHIQ", cmd, sub, version, 0, len(metadata))
                send_record(client, send_key, send_nonce, send_sequence, response)
                send_sequence += 1
                for offset in range(0, len(metadata), 0x200000):
                    send_record(client, send_key, send_nonce, send_sequence, metadata[offset:offset + 0x200000])
                    send_sequence += 1
            else:
                response = struct.pack("<BBHIQ", cmd, sub, version, 0, 0)
                send_record(client, send_key, send_nonce, send_sequence, response)
                send_sequence += 1
                file_id = struct.unpack_from("<I", body, 4)[0]
                send_sequence = send_save_chunks(
                    client, send_key, send_nonce, send_sequence, file_type, file_id
                )
        elif cmd == 0x92:
            response = struct.pack("<BBHIQ", cmd, sub, version, 0, len(body))
            send_record(client, send_key, send_nonce, send_sequence, response)
            send_sequence += 1
            for offset in range(0, len(body), 0x200000):
                send_record(client, send_key, send_nonce, send_sequence, body[offset:offset + 0x200000])
                send_sequence += 1
            break
        elif cmd == 0xB4:
            key = struct.unpack_from("<I", body)[0]
            value_size = struct.unpack_from("<Q", body, 8)[0]
            value = struct.pack("<I", 1) if key == 0x02020000 else bytes(value_size)
            print(f"[data] GRP5 key={key:#x} size={value_size}", flush=True)
            response = struct.pack("<BBHIQ", cmd, sub, version, 0, 0)
            send_record(client, send_key, send_nonce, send_sequence, response)
            send_sequence += 1
            descriptor = struct.pack("<I", 0x35505247) + body[:4] + struct.pack("<Q", body[4]) + body[8:16]
            send_record(client, send_key, send_nonce, send_sequence, descriptor)
            send_sequence += 1
            send_record(client, send_key, send_nonce, send_sequence, value)
            send_sequence += 1
        elif cmd == 0xB5:
            value = user_registry_value(body)
            response = struct.pack("<BBHIQ", cmd, sub, version, 0, 0)
            send_record(client, send_key, send_nonce, send_sequence, response)
            send_sequence += 1
            descriptor = struct.pack("<I", 0x35525547) + body[:12] + body[16:]
            send_record(client, send_key, send_nonce, send_sequence, descriptor)
            send_sequence += 1
            send_record(client, send_key, send_nonce, send_sequence, value)
            send_sequence += 1
        elif cmd in (0xB1, 0xB3):
            response = struct.pack("<BBHIQ", cmd, sub, version, 0, 0)
            send_record(client, send_key, send_nonce, send_sequence, response)
            send_sequence += 1
            if cmd == 0xB3:
                break
        else:
            break


def open_data_listener(family, bind_address, args):
    listener = socket.socket(family, socket.SOCK_STREAM)
    if sys.platform != "win32":    # Windows: plain bind, refused (WinError 10048) while another socket holds the port
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        if family == socket.AF_INET6:
            listener.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
        listener.bind((bind_address, DATA_PORT))
    except OSError:
        listener.close()
        raise
    listener.listen(1)
    threading.Thread(target=data_server, args=(listener, args.oracle_host, args.oracle_port), daemon=True).start()
    return listener


def main():
    global DATA_ADDRESS, ADDRESS_PINNED, COMMAND_PORT, DATA_PORT, SYSTEM_VERSION
    global LOCAL_PSK
    parser = argparse.ArgumentParser(description="Local PS5 Data Transfer source emulator")
    # The UI spawns this module with no argv, so every setting also has an
    # environment form; without that the oracle below defaults to the developer's
    # own LAN and upload fails as soon as the console connects.
    parser.add_argument("--oracle-host", default=os.environ.get("DT_ORACLE_HOST", "192.168.0.125"))
    parser.add_argument("--oracle-port", type=int,
                        default=int(os.environ.get("DT_ORACLE_PORT", "9022")))
    parser.add_argument("--discovery-port", type=int, default=int(os.environ.get("DT_DISCOVERY_PORT", "1006")))
    parser.add_argument("--port", type=int, default=COMMAND_PORT)
    parser.add_argument("--data-port", type=int, default=DATA_PORT)
    parser.add_argument("--ipv6", action="store_true", help="use local PSK derivation instead of the oracle")
    parser.add_argument("--advertise-address", default=os.environ.get("DT_ADVERTISE"),
                        help="PC address to advertise for data connections (IPv4 or IPv6). "
                             "Default: detect the interface the console reaches us on")
    parser.add_argument("--system-version", default=os.environ.get("DT_SYSTEM_VERSION"),
                        help="system-version to advertise over DDP (default 14200007)")
    args = parser.parse_args()
    LOCAL_PSK = args.ipv6       # the fixed local key for --ipv6 only (the editor starts this helper with no arguments)
    COMMAND_PORT = args.port
    DATA_PORT = args.data_port
    if args.system_version:
        SYSTEM_VERSION = str(args.system_version).encode()
    if args.ipv6 and not args.advertise_address:
        parser.error("--ipv6 requires --advertise-address")
    if args.advertise_address:
        try:
            DATA_ADDRESS = packed_address(args.advertise_address)
        except ValueError as exc:
            parser.error(f"--advertise-address is not a valid IP address: {exc}")
        ADDRESS_PINNED = True
        print(f"[ddp] advertising the pinned data address {args.advertise_address}", flush=True)
    print(f"[oracle] deriving keys via {args.oracle_host}:{args.oracle_port}"
          f"{' (not used for --ipv6)' if args.ipv6 else ''}", flush=True)
    family = socket.AF_INET6 if args.ipv6 else socket.AF_INET
    bind_address = "::" if args.ipv6 else "0.0.0.0"
    sys.stdout = Tee(os.environ.get("DT_LOG", "dt.txt"))
    sys.stderr = sys.stdout
    threading.Thread(target=interactive_console, daemon=True).start()

    data_listener = None
    if sys.platform != "darwin":
        data_listener = open_data_listener(family, bind_address, args)
    ipv6_listener = data_listener if args.ipv6 else None

    def prepare_ipv6():
        nonlocal ipv6_listener
        if ipv6_listener is None:
            ipv6_listener = open_data_listener(socket.AF_INET6, "::", args)
            print("[compat] IPv6 data listener ready", flush=True)

    listener = socket.socket(family, socket.SOCK_STREAM)
    if sys.platform != "win32":    # Windows: plain bind (TIME_WAIT does not block it there, a second listener does)
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    listener.bind((bind_address, args.port))
    listener.listen(1)
    threading.Thread(target=discovery_server, args=(args.discovery_port, args.ipv6), daemon=True).start()
    print(f"[tcp] source listening on {args.port}; select {HOST_NAME.decode()} on the PS5", flush=True)
    while True:
        client, address = listener.accept()
        print(f"[tcp] connection from {address}", flush=True)
        if data_listener is None:
            # macOS: the data port opens when the PS5 connects (the state every Mac send-back was verified in).
            data_listener = open_data_listener(family, bind_address, args)
        BUSY.set()
        with client:
            client.settimeout(310)
            try:
                serve_command(client, args.oracle_host, args.oracle_port, prepare_ipv6)
            except (EOFError, OSError, ValueError) as exc:
                print(f"[cmd] session ended: {exc}", flush=True)
        BUSY.clear()
        print(f"[tcp] waiting for the next command connection on {args.port}", flush=True)


if __name__ == "__main__":
    main()
