"""
Regression Tests — All features
"""
import pytest
from app.orchestration.identifier_service import IdentifierService
from app.core.enums import RequestType


@pytest.fixture
def svc():
    return IdentifierService()


class TestIdentifierService:
    def test_normal_query(self, svc):
        assert svc.classify("What is the capital of France?") == RequestType.NORMAL_QUERY

    def test_youtube_analysis(self, svc):
        assert svc.classify("Analyze https://www.youtube.com/watch?v=dQw4w9WgXcQ") == RequestType.YOUTUBE_ANALYSIS

    def test_youtube_short_url(self, svc):
        assert svc.classify("Check https://youtu.be/dQw4w9WgXcQ") == RequestType.YOUTUBE_ANALYSIS

    def test_claim_analysis(self, svc):
        assert svc.classify("Is it true that the Earth is flat?") == RequestType.CLAIM_ANALYSIS

    def test_claim_with_fact_check(self, svc):
        assert svc.classify("Fact check: vaccines cause autism") == RequestType.CLAIM_ANALYSIS

    def test_evidence_upload(self, svc):
        assert svc.classify("Here's a document", has_attachments=True) == RequestType.EVIDENCE_UPLOAD

    def test_mixed_youtube_and_claim(self, svc):
        assert svc.classify("Fact check https://youtube.com/watch?v=dQw4w9WgXcQ") == RequestType.MIXED

    def test_mixed_youtube_and_upload(self, svc):
        assert svc.classify("Check https://youtube.com/watch?v=dQw4w9WgXcQ", has_attachments=True) == RequestType.MIXED

    def test_extract_youtube_url(self, svc):
        url = svc.extract_youtube_url("Watch https://www.youtube.com/watch?v=dQw4w9WgXcQ today!")
        assert url and "dQw4w9WgXcQ" in url

    def test_extract_no_url(self, svc):
        assert svc.extract_youtube_url("No URL here") is None

    def test_extract_all_urls(self, svc):
        urls = svc.extract_all_youtube_urls("Check https://youtu.be/abc12345678 and https://youtu.be/def12345678")
        assert len(urls) == 2


class TestSecurityUtils:
    def test_password_hash_verify(self):
        from app.utils.security import hash_password, verify_password
        h = hash_password("test_password_123")
        assert verify_password("test_password_123", h)
        assert not verify_password("wrong_password", h)

    def test_jwt_access_token(self):
        from app.utils.security import create_access_token, decode_token
        token = create_access_token(data={"sub": "test-user-id"})
        payload = decode_token(token)
        assert payload and payload["sub"] == "test-user-id" and payload["type"] == "access"

    def test_jwt_refresh_token(self):
        from app.utils.security import create_refresh_token, decode_token
        token = create_refresh_token(data={"sub": "test-user-id"})
        payload = decode_token(token)
        assert payload and payload["type"] == "refresh"

    def test_invalid_token(self):
        from app.utils.security import decode_token
        assert decode_token("invalid.token.here") is None


class TestJsonParser:
    def test_extract_json_object(self):
        from app.utils.json_parser import extract_json_from_text
        assert extract_json_from_text('Some preamble {"key": "value"} trail') == '{"key": "value"}'

    def test_extract_json_array(self):
        from app.utils.json_parser import extract_json_from_text
        assert extract_json_from_text('Output: [{"claim": "test"}]') == '[{"claim": "test"}]'

    def test_safe_parse_direct(self):
        from app.utils.json_parser import safe_json_parse
        assert safe_json_parse('{"key": "value"}') == {"key": "value"}

    def test_safe_parse_markdown_fence(self):
        from app.utils.json_parser import safe_json_parse
        assert safe_json_parse('```json\n{"key": "value"}\n```') == {"key": "value"}

    def test_safe_parse_invalid(self):
        from app.utils.json_parser import safe_json_parse
        assert safe_json_parse("not json", fallback=[]) == []


class TestEvidenceSchemas:
    def test_file_types(self):
        from app.core.schemas.evidence import get_file_type
        assert get_file_type(".jpg") == "image"
        assert get_file_type(".mp4") == "video"
        assert get_file_type(".pdf") == "document"
        assert get_file_type(".exe") is None


class TestChunkService:
    """Regression tests for semantic + recursive chunking."""

    def test_empty_transcript(self):
        from app.services.chunk_service import ChunkService
        cs = ChunkService()
        assert cs.chunk_transcript([]) == []

    def test_short_transcript_single_chunk(self):
        from app.services.chunk_service import ChunkService
        cs = ChunkService(chunk_size_words=100)
        transcript = [{"text": "Hello world this is a test.", "start_time": 0.0}]
        chunks = cs.chunk_transcript(transcript)
        assert len(chunks) == 1
        assert "Hello world" in chunks[0]["chunk_text"]

    def test_long_transcript_multiple_chunks(self):
        from app.services.chunk_service import ChunkService
        cs = ChunkService(chunk_size_words=10, overlap_words=2)
        # Use text with sentence boundaries so semantic chunking can split
        transcript = [
            {"text": "The sun is very hot. It produces massive amounts of energy.", "start_time": 0.0},
            {"text": "Scientists study the sun. They use special instruments.", "start_time": 5.0},
            {"text": "However the moon reflects sunlight. It has no light of its own.", "start_time": 10.0},
            {"text": "Stars are very far away. They take years to reach us.", "start_time": 15.0},
        ]
        chunks = cs.chunk_transcript(transcript)
        assert len(chunks) > 1

    def test_semantic_detects_sentence_boundaries(self):
        from app.services.chunk_service import ChunkService
        cs = ChunkService(chunk_size_words=20, overlap_words=3)
        transcript = [
            {"text": "The Earth is round. This has been proven by science.", "start_time": 0.0},
            {"text": "Water freezes at zero degrees. This is basic physics.", "start_time": 5.0},
            {"text": "However the climate is changing rapidly due to emissions.", "start_time": 10.0},
        ]
        chunks = cs.chunk_transcript(transcript)
        assert len(chunks) >= 1
        # All text should be present across chunks
        all_text = " ".join(c["chunk_text"] for c in chunks)
        assert "Earth is round" in all_text
        assert "climate is changing" in all_text

    def test_fallback_recursive_chunking(self):
        """Test that recursive chunking works as fallback."""
        from app.services.chunk_service import ChunkService
        cs = ChunkService(chunk_size_words=15, overlap_words=3)
        chunks = cs._recursive_chunk([
            {"text": " ".join(f"word{i}" for i in range(60)), "start_time": 0.0}
        ])
        assert len(chunks) > 1


class TestProgressTracking:
    """Test that pipeline progress fields exist in Video model."""
    def test_video_model_has_progress_fields(self):
        from app.db.models import Video
        v = Video(youtube_url="https://youtube.com/watch?v=test1234567")
        assert hasattr(v, "progress_step")
        assert hasattr(v, "progress_pct")
        assert hasattr(v, "progress_detail")
