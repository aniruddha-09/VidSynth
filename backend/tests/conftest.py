"""Shared test fixtures."""

import pytest


@pytest.fixture
def sample_transcript_text():
    return (
        "Hello everyone and welcome to today's video. "
        "We're going to be discussing machine learning and artificial intelligence. "
        "First, let's talk about the basics of neural networks. "
        "A neural network is a computing system inspired by biological neural networks. "
        "They consist of interconnected nodes that process information. "
        "Next, we'll look at how transformers have revolutionized NLP. "
        "The transformer architecture uses attention mechanisms to process sequences. "
        "This has led to models like BERT and GPT. "
        "Thank you for watching. Don't forget to subscribe."
    )
