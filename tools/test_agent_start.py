import unittest
import agent_start as a

class AgentStartTests(unittest.TestCase):
    def mock(self, path):
        if "/contents/" in path:
            return {"type":"file","path":path.split("/contents/")[1].split("?")[0],"sha":"b"*40}
        if "/commits/" in path:
            return {"sha":"a"*40,"commit":{"tree":{"sha":"c"*40},"committer":{"date":"2026-12-04T12:00:00Z"}}}
        return {"private":False,"visibility":"public","full_name":path.removeprefix("repos/"),"default_branch":"main"}
    def test_deterministic(self):
        rows=a.collect(self.mock)
        self.assertEqual(len(rows),len(a.REPOS))
        self.assertEqual(a.render(rows),a.render(rows))
        self.assertIn(b"Default-branch observations",a.render(rows)["START.html"])
    def test_refuse_private(self):
        with self.assertRaises(ValueError):
            a.collect(lambda _:{"private":True})
    def test_refuse_incomplete(self):
        with self.assertRaises(ValueError):
            a.render([])
    def test_refuse_bad_file(self):
        def get(path):
            return {"type":"dir"} if "/contents/" in path else self.mock(path)
        with self.assertRaises(ValueError):
            a.collect(get)

    def test_static_complete(self):
        rows=a.collect(self.mock)
        out=a.render(rows)
        self.assertEqual(out["START.html"],out["index.html"])
        self.assertNotIn(b"<script",out["index.html"])
        for row in rows:
            for key in ("commit","tree","branch","commit_time"):
                self.assertIn(row[key].encode(),out["index.html"])
            for file in row["files"]:
                for key in ("path","blob","raw_url"):
                    self.assertIn(file[key].encode(),out["index.html"])
                self.assertIn(file["raw_url"].encode(),out["START.md"])
