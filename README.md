# Layered Defense Blueprint for a Hybrid Cloud Network

## 1. Overview and design principles

A simulated enterprise runs on-premises (DMZ and internal subnets) and in a cloud VPC, linked by an IPsec site-to-site VPN. Attackers target the gaps between these segments, so the blueprint follows four principles:

- **Segmentation:** each zone is a trust boundary with its own firewall.
- **Default deny:** only explicitly listed flows are allowed.
- **Defense in depth:** firewall, IDS/IPS, and malware controls each cover weaknesses in the others.
- **Central visibility:** every layer sends logs to one SIEM monitored by the SOC.

## 2. Network topology

Diagram: `topology.png` (editable in draw.io: `topology.drawio`; regenerate with `python build_diagram.py`).

| Zone | Subnet | Contents | Trust |
|---|---|---|---|
| Internet | - | Untrusted users and attackers | None |
| DMZ | 10.0.10.0/24 | Reverse proxy + WAF, mail gateway + sandbox | Low |
| User LAN | 10.0.20.0/24 | Employee workstations (EDR) | Medium |
| App servers | 10.0.30.0/24 | Internal applications (HIDS) | High |
| Database | 10.0.40.0/24 | Databases (HIDS) | Highest |
| SOC / Mgmt | 10.0.99.0/24 | SIEM, jump host | High |
| Cloud VPC | 10.1.0.0/16 | Public (ALB + WAF) 10.1.0.0/24, app 10.1.1.0/24, data 10.1.2.0/24 | High |

Traffic path: Internet -> FW1 -> DMZ -> FW1 -> App servers -> FW2 -> Database. On-prem and cloud connect only through the IPsec VPN gateway behind FW2. Public cloud traffic enters only through the ALB and cloud WAF.

## 3. Firewall rules per boundary

Full table: `firewall_rules.csv` (20 rules). Summary:

| Boundary | Key rules | Stateful inspection | Application-layer filtering |
|---|---|---|---|
| FW1 Internet-DMZ | Allow only TCP 443 to proxy and TCP 25 to mail gateway | Yes | WAF rules, SMTP filter |
| FW1 DMZ-Internal | Proxy -> app servers TCP 8443 only; deny the rest | Yes | Application-ID (HTTPS API) |
| FW1 Internal-Internet | Users out on 80/443 only | Yes | URL filtering, application-ID, IPS |
| FW2 Internal | Users -> apps only; users cannot reach DB; apps -> DB TCP 5432 | Yes | Application-ID, DB protocol check |
| VPN On-prem <-> Cloud | App -> cloud app TCP 8443; cloud data -> on-prem DB TCP 5432 (replication) | Yes | IPS inside tunnel |
| Cloud perimeter | Internet -> ALB 443; ALB -> app -> data via security groups | Yes (SG) | Cloud WAF managed rules |
| All boundaries | Default deny + logging | - | - |

## 4. IDS/IPS deployment

| Sensor | Type | Placement | Justification |
|---|---|---|---|
| Inline IPS | Network (NIPS) | On FW1, Internet edge | Blocks known exploits and scans before they reach the DMZ |
| Internal NIDS | Network (passive, SPAN) | At FW2 / internal core | Detects lateral movement and east-west attacks; passive so it cannot break internal traffic |
| Cloud NIDS | Network (traffic mirroring) | VPC app and data subnets | Gives cloud traffic the same visibility as on-prem without inline latency |
| HIDS agents | Host-based | App, DB, DMZ, and cloud servers | See encrypted traffic, file changes, and process activity that network sensors cannot |

Network sensors give broad coverage with no software on hosts; host sensors cover encrypted traffic and endpoint behavior. All alerts go to the SIEM, where the SOC correlates them across on-prem and cloud.

## 5. Malware defense strategy

| Layer | Controls |
|---|---|
| Endpoint protection | EDR on workstations and servers (behavior blocking, isolation), application allowlisting on servers, regular patching |
| Email filtering | SPF/DKIM/DMARC checks, antivirus scanning, dangerous attachment blocking, URL rewriting, user phishing reporting |
| Sandboxing (zero-day) | Unknown attachments and downloads are held and detonated in an isolated sandbox; verdict is shared with email gateway, proxy, and EDR to block the file everywhere |
| Network | DNS and URL filtering, IPS signatures, egress FQDN allowlist to block command-and-control |
| Recovery | Immutable offline backups and an incident playbook (isolate host, collect evidence, restore) |

## 6. Risk assessment

Full table: `risk_assessment.csv`.

| # | Threat | Likelihood | Impact | Mitigation control |
|---|---|---|---|---|
| 1 | Phishing with malicious attachment | High | High | Mail gateway + sandbox + EDR |
| 2 | Zero-day exploit on public web app | Medium | High | WAF + inline IPS virtual patching + HIDS |
| 3 | Lateral movement from compromised workstation | Medium | High | FW2 segmentation + east-west NIDS + EDR isolation |
| 4 | Misconfigured cloud security group exposing data | Medium | High | Default-deny cloud rules + config audit alerts |
| 5 | Credential theft / abuse of VPN or admin access | Medium | High | MFA + jump host with logging + restricted VPN rules |
| 6 | Ransomware on servers | Medium | High | EDR + allowlisting + segmentation + offline backups |
| 7 | Data exfiltration over HTTPS or DNS | Low | High | Egress allowlist + URL filtering + NIDS anomaly detection |
| 8 | DDoS on public services | Medium | Medium | Cloud DDoS protection + WAF/ALB rate limiting |

## 7. How the layers compensate for each other

- A phishing file that passes the email filter is caught by the sandbox, then by EDR.
- If an attacker gets past the perimeter, FW2 segmentation and the internal NIDS stop lateral movement.
- Encrypted traffic that network sensors cannot read is covered by HIDS on the hosts.
- Weak cloud settings are caught by default-deny rules and SIEM audit alerts.
