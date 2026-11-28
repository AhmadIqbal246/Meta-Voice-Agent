from django.test import SimpleTestCase

from knowledge.services.chunking_service import normalize_text, split_text


class ChunkingServiceTests(SimpleTestCase):
    def test_empty_text_returns_no_chunks(self):
        self.assertEqual(split_text("   \n\n  "), [])

    def test_short_text_is_single_chunk(self):
        self.assertEqual(split_text("Hello world.", chunk_size=100, overlap=10), ["Hello world."])

    def test_chunks_respect_size_and_cover_text(self):
        sentence = "We are open from nine to five on weekdays. "
        text = sentence * 80
        chunks = split_text(text, chunk_size=300, overlap=60)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk) <= 300 for chunk in chunks))
        self.assertTrue(chunks[0].startswith("We are open"))
        self.assertTrue(chunks[-1].endswith("weekdays."))

    def test_chunks_overlap(self):
        words = " ".join(f"word{i}" for i in range(400))
        chunks = split_text(words, chunk_size=200, overlap=50)
        for previous, current in zip(chunks, chunks[1:]):
            first_word = current.split()[0]
            self.assertIn(first_word, previous)

    def test_prefers_paragraph_breaks(self):
        text = ("A" * 150) + "\n\n" + ("B" * 150)
        chunks = split_text(text, chunk_size=200, overlap=20)
        self.assertEqual(chunks[0], "A" * 150)

    def test_invalid_overlap_raises(self):
        with self.assertRaises(ValueError):
            split_text("text", chunk_size=100, overlap=100)

    def test_normalize_collapses_whitespace(self):
        self.assertEqual(normalize_text("a \t b\r\n\n\n\nc"), "a b\n\nc")
