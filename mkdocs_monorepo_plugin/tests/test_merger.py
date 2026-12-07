#!/usr/bin/env python

import os
import tempfile
import unittest

from mkdocs_monorepo_plugin.merger import Merger


def write(path, content=""):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(content)


class TestMerger(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = self.tmp.name

    def test_merge_copies_sub_site_docs(self):
        root_docs = os.path.join(self.root, "docs")
        sub_docs = os.path.join(self.root, "sub", "docs")
        write(os.path.join(root_docs, "index.md"))
        write(os.path.join(sub_docs, "page.md"))

        merger = Merger({"docs_dir": root_docs})
        merger.append("sub", sub_docs)
        merged = merger.merge()
        self.addCleanup(merger.cleanup)

        self.assertTrue(os.path.isfile(os.path.join(merged, "index.md")))
        self.assertTrue(os.path.isfile(os.path.join(merged, "sub", "page.md")))

    @unittest.skipUnless(hasattr(os, "symlink"), "requires symlink support")
    def test_merge_sub_site_already_symlinked_into_root_docs(self):
        """
        The root docs dir links to a sub-site's docs (e.g. a monorepo that
        symlinks shared docs into the site). The root copy preserves that link at
        the same path the sub-site is merged to, so merging the sub-site would
        copy every file onto itself.
        """
        root_docs = os.path.join(self.root, "docs")
        sub_docs = os.path.join(self.root, "shared", "docs")
        write(os.path.join(root_docs, "index.md"))
        write(os.path.join(sub_docs, "page.md"))
        write(os.path.join(sub_docs, "nested", "deep.md"))

        os.makedirs(os.path.join(root_docs, "apps"))
        os.symlink(sub_docs, os.path.join(root_docs, "apps", "shared"))

        merger = Merger({"docs_dir": root_docs})
        merger.append("apps/shared", sub_docs)
        merged = merger.merge()
        self.addCleanup(merger.cleanup)

        self.assertTrue(os.path.isfile(os.path.join(merged, "index.md")))
        self.assertTrue(os.path.isfile(os.path.join(merged, "apps", "shared", "page.md")))
        self.assertTrue(
            os.path.isfile(os.path.join(merged, "apps", "shared", "nested", "deep.md"))
        )
        # The link is preserved rather than the (potentially large) files copied.
        self.assertTrue(os.path.islink(os.path.join(merged, "apps", "shared")))

        # Edit links still resolve back to the original source files.
        sources = merger.getFilesSourceFolder()
        self.assertEqual(
            sources[os.path.join(merged, "apps", "shared", "page.md")],
            os.path.join(sub_docs, "page.md"),
        )


if __name__ == "__main__":
    unittest.main()
