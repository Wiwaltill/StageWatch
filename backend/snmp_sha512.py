"""One authenticated SNMPv3 GET session per polling round. No external MIB lookup."""

import asyncio
import base64
from contextlib import asynccontextmanager

from pysnmp.hlapi.v3arch import asyncio as snmp
from pysnmp.proto import rfc1905


@asynccontextmanager
async def reader(host, token):
    scheme, user, encoded = token.split(":", 2)
    if scheme != "SHA512":
        raise ValueError()
    engine = snmp.SnmpEngine()
    try:
        auth = snmp.UsmUserData(
            user,
            base64.b64decode(encoded, validate=True),
            authProtocol=snmp.USM_AUTH_HMAC384_SHA512,
        )
        target = await snmp.UdpTransportTarget.create((host, 161), timeout=1, retries=0)

        async def get(prefix, oids):
            requests = {
                tuple(map(int, (prefix + oid).strip(".").split("."))): oid
                for oid in oids
            }
            error, status, _, values = await snmp.get_cmd(
                engine,
                auth,
                target,
                snmp.ContextData(),
                *(snmp.ObjectType(snmp.ObjectIdentity(key)) for key in requests),
                lookupMib=False,
            )
            if error or status:
                raise ConnectionError()
            return {
                requests[tuple(key)]: str(value)[:180]
                for key, value in values
                if tuple(key) in requests
                and not isinstance(
                    value,
                    (
                        rfc1905.NoSuchInstance,
                        rfc1905.NoSuchObject,
                        rfc1905.EndOfMibView,
                    ),
                )
            }

        async def table(prefix, *, binary=False):
            root = tuple(map(int, prefix.split(".")))
            rows = {}
            async for err, status, _, values in snmp.bulk_walk_cmd(
                engine,
                auth,
                target,
                snmp.ContextData(),
                0,
                16,
                snmp.ObjectType(snmp.ObjectIdentity(root)),
                lookupMib=False,
                lexicographicMode=False,
                maxCalls=17,
            ):
                if err or status:
                    raise ConnectionError()
                for key, value in values:
                    if tuple(key)[: len(root)] != root:
                        return rows
                    suffix = tuple(map(int, tuple(key)[len(root) :]))
                    if len(rows) >= 256 or suffix in rows:
                        raise ValueError()
                    if binary:
                        rows[suffix] = value.asOctets()
                    elif prefix.endswith(".1.4.1.1.5") and len(value.asOctets()) == 6:
                        rows[suffix] = value.asOctets().hex(":")
                    else:
                        rows[suffix] = str(value)[:100]
            return rows

        get.table = table
        yield get
    except (asyncio.CancelledError, TimeoutError):
        raise
    except Exception:
        # Never pass library exceptions with USM details to logs or snapshots.
        raise ConnectionError() from None
    finally:
        engine.close_dispatcher()
