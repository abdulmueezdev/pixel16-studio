"""A28 exact palette labels, masked CE and first-index tie parity."""

import onnx
import pytest
import torch

from ml.export_onnx import export_model
from ml.losses import palette_cross_entropy, palette_labels
from ml.model import NAFNetSmall


def test_exact_labels_and_masked_ce():
    palette = NAFNetSmall(classification=True).palettes[1]
    clean = torch.ones(1, 4, 1, 2)
    clean[0, :3, 0, 0] = palette[7]
    clean[0, 3, 0, 1] = 0
    labels = palette_labels(clean, palette)
    assert labels.tolist() == [[[7, -100]]]
    logits = torch.zeros(1, 32, 1, 2, requires_grad=True)
    loss = palette_cross_entropy(logits, labels)
    torch.testing.assert_close(loss, torch.tensor(32.0).log())
    loss.backward()
    assert logits.grad[0, 7, 0, 0] < 0 and not logits.grad[..., 1].any()
    assert palette_cross_entropy(logits, labels.fill_(-100)).item() == 0
    clean[0, :3, 0, 0] = 0.5
    with pytest.raises(ValueError, match="outside theme palette"):
        palette_labels(clean, palette)


def test_classification_tie_export(tmp_path):
    model = NAFNetSmall(classification=True).eval()
    with torch.no_grad():
        model.class_head.weight.zero_()
        model.class_head.bias.zero_()
        model.class_head.bias[[3, 8]] = 1
        result = model(torch.rand(3, 3, 13, 15), "avatar", [0, 1, 2])
        assert torch.equal(
            result, model.palettes[:, 3, :, None, None].expand(3, 3, 13, 15)
        )
    path = tmp_path / "ties.onnx"
    report = export_model(model, path, height=16, width=16)
    assert report["parity"]["theme_ids_checked"] == [0, 1, 2]
    assert report["parity"]["max_abs"] == 0
    graph = onnx.load(path).graph
    assert {"ArgMax", "Gather", "GatherElements"} <= {
        node.op_type for node in graph.node
    }
    types = {item.name: item.data_type for item in graph.initializer}
    for name in ("class_head.weight", "class_head.bias", "palettes"):
        assert types[name] == onnx.TensorProto.FLOAT
