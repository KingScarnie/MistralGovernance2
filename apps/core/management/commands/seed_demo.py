"""Seed the database with realistic demonstration data.

Usage:
    python manage.py seed_demo            # seed only if the register is empty
    python manage.py seed_demo --force    # add demo data even if risks exist
    python manage.py seed_demo --reset    # delete demo data and reseed
"""
import os
import random
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.actions.models import RemediationAction
from apps.assets.models import Asset
from apps.controls.models import Control
from apps.core.models import OrganisationSettings, RiskCategory, RiskSubcategory, record_audit
from apps.risks.models import Risk

User = get_user_model()

TODAY = date.today()

CATEGORIES = [
    ("Infrastructure & Hardware", "#2563eb", ["Servers & storage", "Data centre", "End-user hardware", "Printing & peripherals"]),
    ("Software & Licensing", "#0ea5e9", ["Operating systems", "Business applications", "Licence compliance", "Patch management"]),
    ("Identity & Access Management", "#6366f1", ["Privileged access", "Leavers & joiners", "Multi-factor authentication", "Service accounts"]),
    ("Cybersecurity", "#dc2626", ["Malware & ransomware", "Phishing", "Vulnerability management", "Firewall & perimeter", "Incident response"]),
    ("Data Protection & Privacy", "#7c3aed", ["Backup & recovery", "Data classification", "GDPR compliance", "Retention & disposal"]),
    ("Business Continuity & Disaster Recovery", "#059669", ["Backup services", "DR testing", "Continuity planning"]),
    ("Cloud & Applications", "#0891b2", ["Microsoft 365", "Azure subscription", "SaaS governance"]),
    ("IT Operations & Service Management", "#f59e0b", ["Incident management", "Change management", "Monitoring & alerting", "Capacity management"]),
    ("Third-Party & Supplier Risk", "#9333ea", ["Cloud suppliers", "Managed service providers", "Contract management"]),
    ("Governance & Compliance", "#334155", ["Policy management", "ISO 27001", "Audit findings"]),
    ("People & IT Competency", "#ea580c", ["Security awareness", "Key person dependency", "Skills gap"]),
    ("Physical & Environmental Security", "#64748b", ["Physical access control", "Environmental monitoring"]),
]

ASSETS = [
    ("Microsoft 365", "Service", "Critical", "Microsoft", "Email, Teams, OneDrive and Office suite for all staff."),
    ("SharePoint Online", "Service", "High", "Microsoft", "Corporate intranet and document management."),
    ("Microsoft Entra ID", "Service", "Critical", "Microsoft", "Identity provider, SSO and MFA for all cloud services."),
    ("Corporate network infrastructure", "Network", "Critical", "Cisco / ISP", "Core switching, wireless and WAN connectivity."),
    ("End-user devices", "Endpoint", "Medium", "Dell / Apple", "Laptops and mobile devices for approximately 400 users."),
    ("Finance ERP application", "Application", "Critical", "Sage Group", "Core finance, purchase ledger and reporting."),
    ("Backup services", "Infrastructure", "Critical", "Veeam / Azure", "On-premises Veeam with Azure Blob immutable tier."),
    ("Internet connectivity", "Network", "High", "Primary ISP", "Dual redundant internet circuits, 1 Gbps."),
    ("Virtualisation platform", "Infrastructure", "Critical", "VMware", "VMware vSphere cluster hosting internal workloads."),
    ("Intranet & HR portal", "Application", "Low", "Internal", "Legacy on-premises intranet application."),
]

CONTROLS = [
    ("Endpoint Detection & Response (EDR)", "Technical", "EDR agent deployed to all servers and endpoints with 24/7 alerting.", "Implemented", "High", "SIEM-2024-011"),
    ("Multi-factor authentication", "Technical", "MFA enforced for all users on cloud services via Conditional Access.", "Implemented", "High", "ENTRA-CA-001"),
    ("Daily backup verification", "Operational", "Automated backup job verification with weekly restore test.", "Implemented", "Moderate", "OPS-BKP-W4"),
    ("Vulnerability scanning", "Detective", "Weekly authenticated scans of all servers and monthly external scans.", "Partially Implemented", "Moderate", "VULN-SCAN-Q2"),
    ("Change management process", "Directive", "CAB approval required for all production changes.", "Implemented", "Moderate", "ITIL-CM-v3"),
    ("Security awareness training", "Directive", "Mandatory annual phishing awareness training with monthly simulations.", "Partially Implemented", "Moderate", "HR-SAT-2024"),
    ("Privileged access reviews", "Detective", "Quarterly review of privileged accounts with manager sign-off.", "Not Implemented", "None", ""),
    ("Firewall rule reviews", "Technical", "Semi-annual review of perimeter firewall rule base.", "Partially Implemented", "Moderate", "NET-FW-Q1"),
    ("Incident response plan", "Corrective", "Documented IR plan with contact tree and retainer with external forensics.", "Implemented", "Moderate", "IR-PLAN-v2"),
    ("Disaster recovery runbooks", "Corrective", "Runbooks for critical services; annual DR test completed.", "Partially Implemented", "Moderate", "DR-RB-2024"),
    ("Mobile device management", "Technical", "Intune enrolment required for access to corporate email.", "Implemented", "High", "INTUNE-COMP"),
    ("Supplier security assessments", "Directive", "Security questionnaire completed for critical suppliers before onboarding.", "Not Implemented", "None", ""),
    ("Encryption at rest", "Technical", "BitLocker on endpoints, TDE on SQL Server, SSE on cloud storage.", "Implemented", "High", "SEC-ENC-003"),
    ("Data retention schedule", "Directive", "Documented retention schedule applied to key data stores.", "In Design", "Low", "DPE-RET-draft"),
    ("Environmental monitoring", "Detective", "Temperature and humidity sensors in server room with SMS alerting.", "Implemented", "Moderate", "ENV-MON-01"),
    ("Joiner-mover-leaver process", "Operational", "Automated identity provisioning tied to HR system.", "Partially Implemented", "Moderate", "IAM-JML-v1"),
]


DEMO_USERS = [
    ("admin", "Alex", "Admin", "admin@example.com", "administrator", True),
    ("demo", "Dana", "Demo", "demo@example.com", "standard", False),
    ("rjones", "Rachel", "Jones", "rjones@example.com", "standard", False),
    ("msingh", "Manpreet", "Singh", "msingh@example.com", "standard", False),
    ("klee", "Kevin", "Lee", "klee@example.com", "standard", False),
    ("acosta", "Ana", "Costa", "acosta@example.com", "standard", False),
]


def make_users():
    for username, first, last, email, role, is_admin in DEMO_USERS:
        password = os.environ.get("DEMO_ADMIN_PASSWORD" if is_admin else "DEMO_PASSWORD",
                                  "ChangeMe!2024" if is_admin else "Demo!2024")
        user, created = User.objects.get_or_create(
            username=username,
            defaults={"first_name": first, "last_name": last, "email": email, "role": role},
        )
        user.first_name, user.last_name, user.email, user.role = first, last, email, role
        user.is_staff = is_admin
        user.is_superuser = is_admin
        user.is_active = True
        if created or not user.has_usable_password():
            user.set_password(password)
        user.save()
    team = User.objects.filter(username__in=[u for u, *_ in DEMO_USERS[2:5]])
    return User.objects.get(username="admin"), team.first()


def make_categories():
    subs = []
    for order, (name, colour, sub_names) in enumerate(CATEGORIES, start=1):
        cat = RiskCategory.objects.create(
            name=name, colour=colour, display_order=order * 10,
            description=f"Risks relating to {name.lower()}.",
        )
        for sub in sub_names:
            subs.append(RiskSubcategory.objects.create(category=cat, name=sub))
    return subs


def make_assets():
    owners = ["Finance Director", "COO", "Head of IT", "HR Director", "Operations Manager"]
    suppliers = [a[3] for a in ASSETS]
    return [
        Asset.objects.create(
            name=name, asset_type=atype, criticality=crit, supplier=sup,
            description=desc, business_owner=owners[i % len(owners)],
            technical_owner="IT Infrastructure Team" if atype in ("Infrastructure", "Network") else "IT Applications Team",
            dependencies="Microsoft Entra ID, corporate network" if i > 2 else "Corporate network",
            lifecycle_status="End of Life" if "Intranet" in name else "Active",
        )
        for i, (name, atype, crit, sup, desc) in enumerate(ASSETS)
    ]


def make_controls(admin, team):
    owners = [admin, team] * 8
    last = TODAY - timedelta(days=random.randint(30, 300))
    return [
        Control.objects.create(
            name=name, category=cat, description=desc, owner=owners[i % 2],
            implementation_status=status, effectiveness=eff, evidence_reference=evidence,
            last_reviewed=last if status != "Not Implemented" else None,
            next_review=TODAY + timedelta(days=random.randint(-20, 200)),
        )
        for i, (name, cat, desc, status, eff, evidence) in enumerate(CONTROLS)
    ]


RISK_BLUEPRINTS = [
    # (title, category_idx, sub_idx, L, I, rL, rI, treatment, status, days_to_review, regulatory)
    ("Ransomware attack encrypting critical file servers", 3, 0, 4, 5, 4, 4, "Mitigate", "In Progress", 12, True),
    ("Business email compromise of finance staff", 3, 1, 4, 4, 2, 4, "Mitigate", "In Progress", 25, True),
    ("Unpatched critical vulnerabilities on internet-facing systems", 3, 2, 4, 5, 4, 4, "Mitigate", "Monitoring", 40, True),
    ("Loss of Entra ID / identity outage blocks all cloud access", 2, 2, 2, 5, 2, 4, "Mitigate", "Monitoring", 60, False),
    ("Microsoft 365 tenant misconfiguration exposing data", 6, 0, 3, 4, 2, 3, "Mitigate", "In Progress", 18, True),
    ("GDPR non-compliance in marketing data processing", 4, 2, 3, 5, 3, 5, "Mitigate", "Open", 5, True),
    ("Backup failure for finance ERP database", 4, 0, 3, 5, 3, 4, "Mitigate", "In Progress", 30, False),
    ("Prolonged internet outage affecting all sites", 0, 0, 3, 4, 2, 3, "Mitigate", "Monitoring", 45, False),
    ("VMware cluster capacity exhaustion", 0, 0, 4, 3, 3, 2, "Mitigate", "Open", 20, False),
    ("Untested disaster recovery plan for ERP", 5, 2, 3, 5, 3, 4, "Mitigate", "In Progress", 35, False),
    ("Privileged account sprawl in Active Directory", 2, 0, 4, 4, 3, 4, "Mitigate", "Open", 3, False),
    ("Departing staff retain access to critical systems", 2, 1, 3, 4, 2, 3, "Mitigate", "In Progress", 15, False),
    ("Key supplier insolvency (managed service provider)", 8, 1, 2, 4, 2, 3, "Transfer", "Monitoring", 70, False),
    ("SaaS application without security assessment", 8, 0, 4, 3, 3, 2, "Mitigate", "Open", 22, False),
    ("Phishing attack leading to credential theft", 3, 1, 5, 4, 3, 3, "Mitigate", "Monitoring", 10, True),
    ("Server room cooling failure", 11, 1, 2, 4, 2, 3, "Mitigate", "Monitoring", 55, False),
    ("Unauthorised physical access to comms room", 11, 0, 2, 4, 1, 4, "Mitigate", "Open", 28, False),
    ("Shadow IT usage of unsanctioned cloud services", 6, 2, 4, 3, 3, 2, "Mitigate", "Open", 33, False),
    ("Legacy intranet running unsupported OS", 1, 0, 4, 3, 4, 2, "Mitigate", "In Progress", 8, False),
    ("Licence non-compliance audit finding", 1, 2, 3, 3, 2, 2, "Mitigate", "Monitoring", 50, False),
    ("Single points of failure in IT team knowledge", 10, 1, 4, 3, 3, 2, "Mitigate", "In Progress", 14, False),
    ("Change management bypass causing outages", 7, 1, 3, 3, 2, 2, "Mitigate", "Monitoring", 42, False),
    ("Insufficient monitoring of critical systems", 7, 2, 3, 4, 2, 3, "Mitigate", "Open", 6, False),
    ("ISO 27001 certification gap in risk treatment", 9, 1, 2, 3, 1, 3, "Mitigate", "In Progress", 65, False),
    ("Accepted risk: minor peripheral hardware failures", 0, 3, 2, 1, None, None, "Accept", "Accepted", None, False),
    ("Accepted risk: infrequent legacy report usage", 1, 1, 1, 2, None, None, "Accept", "Accepted", None, False),
    ("Critical firewall appliance past end of support", 3, 3, 3, 5, 4, 4, "Mitigate", "Open", 2, True),
    ("Obsolete equipment in office A expanding attack surface", 0, 0, 2, 3, 2, 2, "Mitigate", "Open", 24, False),
    ("Third-party file transfer tool vulnerability", 8, 0, 3, 4, 2, 3, "Mitigate", "In Progress", 30, True),
    ("Seasonal staff onboarding delays for system access", 10, 0, 3, 2, 2, 1, "Mitigate", "Monitoring", 38, False),
]


def make_risks(admin, team, subs, assets, controls):
    owners = User.objects.filter(username__in=["rjones", "msingh", "klee", "acosta"])
    for idx, (title, c_idx, s_idx, L, I, rL, rI, treatment, status, days, regulatory) in enumerate(RISK_BLUEPRINTS, start=1):
        cat = RiskCategory.objects.order_by("display_order")[c_idx]
        sub = [s for s in subs if s.category_id == cat.id][s_idx % max(1, len([s for s in subs if s.category_id == cat.id]))]
        identified = TODAY - timedelta(days=random.randint(40, 400))
        risk = Risk(
            title=title, description=(
                f"{title}. This risk was identified during routine IT governance reviews and affects "
                f"{cat.name.lower()}. Exploitation or occurrence would have a material effect on the "
                f"organisation's operations and requires appropriate treatment."
            ),
            category=cat, subcategory=sub,
            date_identified=identified, identified_by=admin,
            likelihood=L, impact=I,
            residual_likelihood=rL, residual_impact=rI,
            existing_controls="See linked controls; periodic reviews performed by the IT team.",
            owner=owners[idx % owners.count()],
            action_owner=team if idx % 2 else owners[idx % owners.count()],
            treatment=treatment, status=status,
            target_resolution_date=TODAY + timedelta(days=random.randint(-30, 220)),
            next_review_date=TODAY + timedelta(days=days) if days is not None else None,
            review_frequency=random.choice(["Monthly", "Quarterly", "Semi-annual", "Annual"]),
            business_impact="Operational disruption, potential regulatory exposure and reputational damage.",
            regulatory_relevance=regulatory,
            comments="Imported from the corporate risk review workshop.",
            created_by=admin, modified_by=admin,
        )
        risk.save()
        risk.assets.set(random.sample(list(assets), k=random.randint(1, 3)))
        risk.controls.set(random.sample(list(controls), k=random.randint(1, 4)))
        record_audit(risk, admin, "create")


ACTION_BLUEPRINTS = [
    ("Deploy EDR to remaining 40 legacy servers", "Critical", "In Progress", 92, -12),
    ("Enforce MFA registration for shared mailboxes", "High", "In Progress", 60, -6),
    ("Patch internet-facing VPN appliance", "Critical", "Not Started", 0, -21),
    ("Complete privileged access review", "High", "Not Started", 0, -4),
    ("Restore-test finance ERP backups", "High", "In Progress", 45, 4),
    ("Run DR test for ERP failover", "Medium", "Not Started", 0, 14),
    ("Refresh firewall rule base review", "Medium", "In Progress", 30, 26),
    ("Deploy Intune to contractor laptops", "Medium", "In Progress", 75, 9),
    ("Procure replacement firewall", "Critical", "In Progress", 40, 33),
    ("Deliver phishing awareness refreshers", "Medium", "On Hold", 20, 18),
    ("Document retention schedule for Teams data", "Low", "Not Started", 0, 48),
    ("Implement JML automation phase 1", "High", "In Progress", 55, 21),
    ("Retire legacy intranet servers", "Low", "Not Started", 0, 60),
    ("Commission capacity plan for VMware cluster", "Medium", "In Progress", 35, 40),
    ("Complete SaaS security assessment questionnaire", "Medium", "Not Started", 0, 12),
    ("Close out ISO 27001 statement of applicability gaps", "High", "In Progress", 65, 75),
]


def make_actions(admin, team):
    risks = list(Risk.objects.order_by("pk"))
    owners = list(User.objects.filter(username__in=["rjones", "msingh", "klee", "acosta", "demo"]))
    for i, (desc, priority, status, progress, due_offset) in enumerate(ACTION_BLUEPRINTS):
        risk = risks[(i * 2) % len(risks)]
        start = TODAY + timedelta(days=min(-1, due_offset - 30))
        action = RemediationAction(
            risk=risk, description=desc, owner=owners[i % len(owners)],
            priority=priority, status=status, progress=progress,
            start_date=start, due_date=TODAY + timedelta(days=due_offset),
            comments="Tracked in weekly IT governance meeting.",
            created_by=admin, modified_by=admin,
        )
        if status == "Completed":
            action.completion_date = TODAY - timedelta(days=2)
        action.save()
        record_audit(action, admin, "create")


class Command(BaseCommand):
    help = "Seed demonstration data (users, categories, assets, controls, risks, actions)."

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Seed even if risks already exist")
        parser.add_argument("--reset", action="store_true", help="Delete existing demo records first")

    def handle(self, *args, **options):
        random.seed(42)
        if options["reset"]:
            self._wipe()
        if Risk.objects.exists() and not options["force"]:
            self.stdout.write(self.style.WARNING("Risks already exist — skipping. Use --force or --reset."))
            return

        OrganisationSettings.load()
        admin, team = make_users()
        if not RiskCategory.objects.exists():
            subs = make_categories()
        else:
            subs = list(RiskSubcategory.objects.all())
        assets = list(Asset.objects.all()) or make_assets()
        controls = list(Control.objects.all()) or make_controls(admin, team)
        if not Risk.objects.exists() or options["reset"] or options["force"]:
            make_risks(admin, team, subs, assets, controls)
        if not RemediationAction.objects.exists():
            make_actions(admin, team)
        self.stdout.write(self.style.SUCCESS(
            f"Demo data ready: {User.objects.count()} users, {RiskCategory.objects.count()} categories, "
            f"{Asset.objects.count()} assets, {Control.objects.count()} controls, "
            f"{Risk.objects.count()} risks, {RemediationAction.objects.count()} actions."
        ))

    def _wipe(self):
        RemediationAction.objects.all().delete()
        Risk.objects.all().delete()
        Control.objects.all().delete()
        Asset.objects.all().delete()
        RiskSubcategory.objects.all().delete()
        RiskCategory.objects.all().delete()
        User.objects.exclude(username="admin").filter(is_superuser=False).delete()
        self.stdout.write("Existing demo data removed.")
