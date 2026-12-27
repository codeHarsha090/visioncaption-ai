"""
Citation Service - Reference generation for AI models and datasets.

This service provides citations for all AI models, datasets,
and documentation used in the analysis pipeline.
"""

from django.conf import settings


class CitationService:
    """
    Service for generating references and citations.
    """
    
    # Reference database
    REFERENCES = [
        {
            'title': 'BLIP: Bootstrapping Language-Image Pre-training',
            'url': 'https://arxiv.org/abs/2201.12086',
            'source_type': 'model',
            'citation_note': 'Salesforce BLIP model for image captioning'
        },
        {
            'title': 'Vision Transformer (ViT)',
            'url': 'https://arxiv.org/abs/2010.11929',
            'source_type': 'model',
            'citation_note': 'Transformer-based visual feature extraction'
        },
        {
            'title': 'YOLO: You Only Look Once',
            'url': 'https://arxiv.org/abs/1506.02640',
            'source_type': 'model',
            'citation_note': 'Real-time object detection model'
        },
        {
            'title': 'MS COCO Dataset',
            'url': 'https://cocodataset.org/',
            'source_type': 'dataset',
            'citation_note': 'Benchmark dataset for object detection and captioning'
        },
        {
            'title': 'DETR: End-to-End Object Detection with Transformers',
            'url': 'https://arxiv.org/abs/2005.12872',
            'source_type': 'model',
            'citation_note': 'Transformer-based object detection model (facebook/detr-resnet-50)'
        },
        {
            'title': 'CIDEr Metric',
            'url': 'https://arxiv.org/abs/1411.5726',
            'source_type': 'paper',
            'citation_note': 'Consensus-based image description evaluation'
        },
        {
            'title': 'Django Web Framework',
            'url': 'https://www.djangoproject.com/',
            'source_type': 'documentation',
            'citation_note': 'Python web framework for backend'
        },
        {
            'title': 'Bootstrap 5 Documentation',
            'url': 'https://getbootstrap.com/docs/5.3/',
            'source_type': 'documentation',
            'citation_note': 'CSS framework for responsive UI'
        },
        {
            'title': 'SQLite Documentation',
            'url': 'https://www.sqlite.org/docs.html',
            'source_type': 'documentation',
            'citation_note': 'Lightweight embedded database'
        },
        {
            'title': 'EasyOCR',
            'url': 'https://github.com/JaidedAI/EasyOCR',
            'source_type': 'library',
            'citation_note': 'Ready-to-use OCR with deep learning'
        },
        {
            'title': 'Hugging Face Transformers',
            'url': 'https://huggingface.co/docs/transformers/',
            'source_type': 'library',
            'citation_note': 'NLP and vision-language models library'
        }
    ]
    
    def __init__(self):
        pass
    
    def get_references(self, limit=None):
        """
        Get references for the analysis.
        
        Args:
            limit: Optional limit on number of references
            
        Returns:
            List of reference dictionaries
        """
        refs = self.REFERENCES[:limit] if limit else self.REFERENCES
        return refs
    
    def get_model_references(self):
        """
        Get only model-related references.
        
        Returns:
            List of model references
        """
        return [r for r in self.REFERENCES if r['source_type'] == 'model']

    def get_dataset_references(self):
        """
        Get only dataset-related references.

        Returns:
            List of dataset references
        """
        return [r for r in self.REFERENCES if r['source_type'] == 'dataset']

    def get_documentation_references(self):
        """
        Get only documentation references.

        Returns:
            List of documentation references
        """
        return [r for r in self.REFERENCES if r['source_type'] == 'documentation']
    
    def format_citation(self, reference):
        """
        Format a reference as a citation string.
        
        Args:
            reference: Reference dictionary
            
        Returns:
            Formatted citation string
        """
        return f"{reference['title']}. {reference['citation_note']}. Available at: {reference['url']}"