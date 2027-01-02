import importlib.util
import json
import os
import unittest
from unittest.mock import patch, MagicMock

from navigator import cloud_sync


class CloudTransportTest(unittest.TestCase):
    def test_device_token_is_not_in_url_or_body(self):
        token = "a" * 64
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'{"profiles":[]}'
        opener = MagicMock()
        opener.open.return_value = response
        with patch.object(cloud_sync, "build_opener", return_value=opener):
            self.assertEqual(cloud_sync.request("list", token=token), {"profiles": []})
        req = opener.open.call_args.args[0]
        self.assertEqual(req.full_url, cloud_sync.ENDPOINT)
        self.assertEqual(req.get_header("Authorization"), "Bearer " + token)
        self.assertEqual(json.loads(req.data), {"action": "list"})
        self.assertNotIn(token.encode(), req.data)

    def test_invalid_token_and_oversize_never_request(self):
        with patch.object(cloud_sync, "build_opener") as opener:
            with self.assertRaises(cloud_sync.CloudError):
                cloud_sync.request("list", token="not-a-token")
            with self.assertRaises(cloud_sync.CloudError):
                cloud_sync.request("put", {"document": "x" * cloud_sync.MAX_BYTES})
            opener.assert_not_called()

    def test_no_plaintext_fallback(self):
        journal = MagicMock()
        with patch.object(cloud_sync, "_dpapi", side_effect=cloud_sync.CloudError("failure")):
            with self.assertRaises(cloud_sync.CloudError):
                cloud_sync.save_token(journal, "a" * 64)
        journal.put.assert_not_called()

    @unittest.skipUnless(os.name == "nt", "Windows DPAPI")
    def test_dpapi_round_trip(self):
        token = b"b" * 64
        protected = cloud_sync._dpapi(token)
        self.assertNotEqual(protected, token)
        self.assertEqual(cloud_sync._dpapi(protected, decrypt=True), token)


@unittest.skipUnless(importlib.util.find_spec("PySide6"), "Needs Qt")
class CloudDialogTest(unittest.TestCase):
    def test_initial_dialog_has_no_network_or_upload(self):
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from PySide6.QtWidgets import QApplication
        from navigator.ui import Controller
        from navigator.cloud_ui import CloudDialog
        app = QApplication.instance() or QApplication([])
        controller = Controller(":memory:")
        self.addCleanup(controller.close)
        with patch("navigator.cloud_ui.request") as request:
            dialog = CloudDialog(controller)
            self.assertFalse(dialog.upload.isEnabled())
            self.assertTrue(dialog.pair.isEnabled())
            request.assert_not_called()
            dialog.close()
