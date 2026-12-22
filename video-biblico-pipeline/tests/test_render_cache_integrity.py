from vbp.media import _valid_render_cache, sha256_file

def test_cache_integrity(tmp_path):
    clip=tmp_path/"clip.mp4"
    stamp=tmp_path/"clip.hash"
    clip.write_bytes(b"fixture")
    stamp.write_text("key\n"+sha256_file(clip))
    assert _valid_render_cache(clip,stamp,"key")
    assert not _valid_render_cache(clip,stamp,"other")
    clip.write_bytes(b"altered")
    assert not _valid_render_cache(clip,stamp,"key")

def test_legacy_and_empty(tmp_path):
    clip=tmp_path/"clip.mp4"
    stamp=tmp_path/"clip.hash"
    clip.write_bytes(b"fixture")
    stamp.write_text("key")
    assert not _valid_render_cache(clip,stamp,"key")
    clip.write_bytes(b"")
    stamp.write_text("key\n"+sha256_file(clip))
    assert not _valid_render_cache(clip,stamp,"key")
