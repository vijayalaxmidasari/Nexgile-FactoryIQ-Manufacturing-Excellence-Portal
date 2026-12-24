"""
Starter views for FactoryIQ portal home (protected behind authentication).
"""
from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def home(request):
    """Render the FactoryIQ portal overview shell."""
    modules = [
        {
            "title": "Program / Project Tracking",
            "icon": "bi-kanban",
            "status": "Active",
            "url": "/programs/",
            "description": "Portfolios, milestones, tasks, budgets, and risk logs.",
        },
        {
            "title": "Production Visibility",
            "icon": "bi-cpu",
            "status": "Active",
            "url": "/production/",
            "description": "Plants, production lines, work orders, shift logs, and OEE.",
        },
        {
            "title": "Quality Management & Compliance",
            "icon": "bi-shield-check",
            "status": "Active",
            "url": "/quality/",
            "description": "Inspections, NCRs, CAPA tracking, and compliance records.",
        },
        {
            "title": "Supply Chain & Materials",
            "icon": "bi-truck",
            "status": "Active",
            "url": "/supply-chain/",
            "description": "Suppliers, materials, inventory alerts, and purchase orders.",
        },
        {
            "title": "After-Sales Service",
            "icon": "bi-headset",
            "status": "Active",
            "url": "/after-sales/",
            "description": "Service tickets, SLA tracking, warranty claims, and RMAs.",
        },
        {
            "title": "Collaboration, Docs & Knowledge",
            "icon": "bi-folder2-open",
            "status": "Active",
            "url": "/collaboration/",
            "description": "Document library, knowledge base articles, and collaboration.",
        },
    ]
    return render(request, "home.html", {"modules": modules})
