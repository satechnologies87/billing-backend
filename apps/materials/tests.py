from decimal import Decimal
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.materials.models import (
    Material, MaterialCategory, MaterialEntry, Supplier, Unit,
)
from apps.projects.models import Project

User = get_user_model()


class MaterialsAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="contractor1",
            email="c1@example.com",
            phone="9000000001",
            password="Password123!",
        )
        self.other_user = User.objects.create_user(
            username="contractor2",
            email="c2@example.com",
            phone="9000000002",
            password="Password123!",
        )
        self.project = Project.objects.create(
            name="Villa One",
            owner_name="Arun",
            budget=Decimal("500000.00"),
            created_by=self.user,
        )
        self.other_project = Project.objects.create(
            name="Other Site",
            owner_name="Bala",
            budget=Decimal("100000.00"),
            created_by=self.other_user,
        )
        self.client.force_authenticate(user=self.user)

    def test_seeded_units_and_categories(self):
        res_units = self.client.get("/api/materials/units/")
        self.assertEqual(res_units.status_code, 200)
        self.assertGreaterEqual(len(res_units.data), 8)
        unit_names = {u["name"] for u in res_units.data}
        self.assertIn("Bag", unit_names)
        self.assertIn("Piece", unit_names)

        res_cats = self.client.get("/api/materials/categories/")
        self.assertEqual(res_cats.status_code, 200)
        cat_names = {c["name"] for c in res_cats.data}
        self.assertIn("Masonry", cat_names)
        self.assertIn("Electrical", cat_names)

    def test_category_crud_duplicate_and_protected_delete(self):
        # Create
        res = self.client.post(
            "/api/materials/categories/",
            {"name": "Flooring", "description": "Tiles, marble, granite"},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        cat_id = res.data["id"]

        # Duplicate -> 400
        dup = self.client.post(
            "/api/materials/categories/",
            {"name": "Flooring", "description": "Duplicate"},
            format="json",
        )
        self.assertEqual(dup.status_code, 400)
        self.assertIn("name", dup.data)

        # Patch
        upd = self.client.patch(
            f"/api/materials/categories/{cat_id}/",
            {"description": "Tiles, marble, granite, vitrified"},
            format="json",
        )
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.data["description"], "Tiles, marble, granite, vitrified")

        # Reference in a material -> delete blocked with 400
        unit = Unit.objects.first()
        Material.objects.create(
            name="Italian Marble",
            category_id=cat_id,
            unit=unit,
            default_unit_price=Decimal("250.00"),
            created_by=self.user,
        )
        blocked = self.client.delete(f"/api/materials/categories/{cat_id}/")
        self.assertEqual(blocked.status_code, 400)
        self.assertIn("detail", blocked.data)

        # Archive instead via PATCH is_active: false
        archived = self.client.patch(
            f"/api/materials/categories/{cat_id}/",
            {"is_active": False},
            format="json",
        )
        self.assertEqual(archived.status_code, 200)
        self.assertFalse(archived.data["is_active"])

    def test_material_catalog_crud_and_duplicate_validation(self):
        cat = MaterialCategory.objects.get(name="Masonry")
        unit = Unit.objects.get(name="Bag")

        res = self.client.post(
            "/api/materials/catalog/",
            {
                "name": "OPC Cement 50kg",
                "category": cat.id,
                "unit": unit.id,
                "default_unit_price": "480.00",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["category_name"], "Masonry")
        self.assertEqual(res.data["unit_short"], "bag")
        mat_id = res.data["id"]

        # Duplicate for same user -> 400
        dup = self.client.post(
            "/api/materials/catalog/",
            {
                "name": "OPC Cement 50kg",
                "category": cat.id,
                "unit": unit.id,
                "default_unit_price": "490.00",
            },
            format="json",
        )
        self.assertEqual(dup.status_code, 400)

        # Filter by category
        listed = self.client.get(f"/api/materials/catalog/?category={cat.id}")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.data), 1)

        # Patch & Delete (unreferenced)
        upd = self.client.patch(
            f"/api/materials/catalog/{mat_id}/",
            {"default_unit_price": "495.00"},
            format="json",
        )
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.data["default_unit_price"], "495.00")

        deleted = self.client.delete(f"/api/materials/catalog/{mat_id}/")
        self.assertEqual(deleted.status_code, 204)

    def test_supplier_crud_and_entry_set_null_on_delete(self):
        cat = MaterialCategory.objects.get(name="Masonry")
        unit = Unit.objects.get(name="Bag")
        mat = Material.objects.create(
            name="PPC Cement",
            category=cat,
            unit=unit,
            default_unit_price=Decimal("450.00"),
            created_by=self.user,
        )

        sup_res = self.client.post(
            "/api/materials/suppliers/",
            {"name": "Sharma Traders", "phone": "9876543210", "address": "MG Road, Kochi"},
            format="json",
        )
        self.assertEqual(sup_res.status_code, 201)
        sup_id = sup_res.data["id"]

        # Create entry pointing to supplier
        entry_res = self.client.post(
            f"/api/projects/{self.project.id}/materials/",
            {
                "material": mat.id,
                "supplier": sup_id,
                "date": "2026-12-16",
                "quantity": "10",
                "unit_price": "450.00",
                "status": "delivered",
                "note": "foundation",
            },
            format="json",
        )
        self.assertEqual(entry_res.status_code, 201)
        self.assertEqual(entry_res.data["amount"], "4500.00")
        entry_id = entry_res.data["id"]

        # Delete supplier -> entry stays with supplier=None
        del_sup = self.client.delete(f"/api/materials/suppliers/{sup_id}/")
        self.assertEqual(del_sup.status_code, 204)

        refetched = self.client.get(f"/api/projects/{self.project.id}/materials/{entry_id}/")
        self.assertEqual(refetched.status_code, 200)
        self.assertIsNone(refetched.data["supplier"])
        self.assertIsNone(refetched.data["supplier_name"])

    def test_project_entries_filters_patch_and_summary(self):
        masonry = MaterialCategory.objects.get(name="Masonry")
        painting = MaterialCategory.objects.get(name="Painting")
        bag = Unit.objects.get(name="Bag")
        litre = Unit.objects.get(name="Litre")

        cement = Material.objects.create(
            name="OPC Cement 50kg", category=masonry, unit=bag,
            default_unit_price=Decimal("480.00"), created_by=self.user,
        )
        primer = Material.objects.create(
            name="Primer 20L", category=painting, unit=litre,
            default_unit_price=Decimal("660.00"), created_by=self.user,
        )

        # Empty summary first
        empty_sum = self.client.get(f"/api/projects/{self.project.id}/materials/summary/")
        self.assertEqual(empty_sum.status_code, 200)
        self.assertEqual(empty_sum.data["entries"], 0)
        self.assertEqual(empty_sum.data["total_amount"], "0.00")
        self.assertEqual(empty_sum.data["by_category"], [])
        self.assertEqual(empty_sum.data["by_material"], [])

        # Add two entries
        e1 = self.client.post(
            f"/api/projects/{self.project.id}/materials/",
            {"material": cement.id, "date": "2026-12-16", "quantity": "50", "unit_price": "480.00", "status": "delivered"},
            format="json",
        )
        self.assertEqual(e1.status_code, 201)
        self.assertEqual(e1.data["amount"], "24000.00")

        e2 = self.client.post(
            f"/api/projects/{self.project.id}/materials/",
            {"material": primer.id, "date": "2026-12-18", "quantity": "10", "unit_price": "660.00", "status": "ordered"},
            format="json",
        )
        self.assertEqual(e2.status_code, 201)
        self.assertEqual(e2.data["amount"], "6600.00")

        # Patch e1 recalculates amount
        patched = self.client.patch(
            f"/api/projects/{self.project.id}/materials/{e1.data['id']}/",
            {"quantity": "55", "unit_price": "485.00"},
            format="json",
        )
        self.assertEqual(patched.status_code, 200)
        self.assertEqual(patched.data["amount"], "26675.00")

        # Filter by status=ordered
        ordered = self.client.get(f"/api/projects/{self.project.id}/materials/?status=ordered")
        self.assertEqual(ordered.status_code, 200)
        self.assertEqual(len(ordered.data), 1)
        self.assertEqual(ordered.data[0]["id"], e2.data["id"])

        # Summary across all entries
        summary = self.client.get(f"/api/projects/{self.project.id}/materials/summary/")
        self.assertEqual(summary.status_code, 200)
        self.assertEqual(summary.data["entries"], 2)
        self.assertEqual(summary.data["total_amount"], "33275.00")
        self.assertEqual(len(summary.data["by_category"]), 2)
        self.assertEqual(len(summary.data["by_material"]), 2)

        # Material referenced by entry cannot be hard-deleted -> 400
        blocked_mat = self.client.delete(f"/api/materials/catalog/{cement.id}/")
        self.assertEqual(blocked_mat.status_code, 400)

        # Project total_spent includes material_spent
        proj_res = self.client.get(f"/api/projects/{self.project.id}/")
        self.assertEqual(proj_res.status_code, 200)
        self.assertEqual(Decimal(str(proj_res.data["material_spent"])), Decimal("33275.00"))
        self.assertEqual(Decimal(str(proj_res.data["total_spent"])), Decimal("33275.00"))

        # Other user cannot access this project's materials
        self.client.force_authenticate(user=self.other_user)
        forbidden = self.client.get(f"/api/projects/{self.project.id}/materials/")
        self.assertEqual(forbidden.status_code, 404)
