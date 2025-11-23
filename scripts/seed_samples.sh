#!/usr/bin/env bash
set -euo pipefail

# Seed sample data for corrosion inspection agent
# This script creates sample PDF files and uploads them to S3 for testing

echo "🌱 Seeding sample data for Corrosion Inspection Agent..."

# Check required environment variables
: "${AWS_REGION:?Environment variable AWS_REGION is required}"
: "${INSPECTION_BUCKET:?Environment variable INSPECTION_BUCKET is required}"

echo "Region: $AWS_REGION"
echo "Inspection bucket: $INSPECTION_BUCKET"

# Create data directories if they don't exist
mkdir -p data/samples
mkdir -p data/output

# Function to create sample PDF content using Python
create_sample_pdf() {
    local filename=$1
    local content_type=$2
    
    echo "Creating sample PDF: $filename ($content_type)"
    
    # Create a Python script to generate PDF
    cat > /tmp/create_pdf.py << 'EOF'
import sys
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from datetime import datetime

def create_inspection_pdf(filename, content_type):
    doc = SimpleDocTemplate(filename, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    # Title
    title = Paragraph(f"CORROSION INSPECTION REPORT - {content_type.upper()}", styles['Title'])
    story.append(title)
    story.append(Spacer(1, 12))
    
    # Header info
    header_text = f"""
    <b>Inspection Date:</b> {datetime.now().strftime('%Y-%m-%d')}<br/>
    <b>Inspector:</b> John Smith, Level III<br/>
    <b>Asset:</b> Offshore Platform Alpha<br/>
    <b>Location:</b> North Sea, Sector 7<br/>
    <b>Report ID:</b> INS-{datetime.now().strftime('%Y%m%d')}-001
    """
    header = Paragraph(header_text, styles['Normal'])
    story.append(header)
    story.append(Spacer(1, 20))
    
    if content_type == "critical":
        findings_text = """
        <b>CRITICAL FINDINGS IDENTIFIED</b><br/><br/>
        
        <b>Component:</b> Pump A12 - Main Seawater Intake<br/>
        <b>Location:</b> Deck 3, Port Side<br/>
        <b>Defect Type:</b> Severe pitting corrosion<br/>
        <b>Measurements:</b><br/>
        - Wall thickness: 8.5mm (nominal 12mm)<br/>
        - Pit depth: 6.2mm<br/>
        - Affected area: 15.3 cm²<br/>
        - Remaining life: 3-6 months<br/><br/>
        
        <b>IMMEDIATE ACTION REQUIRED</b><br/>
        Recommend immediate shutdown and patch repair. Schedule ultrasonic testing within 48 hours.
        Safety risk identified due to potential failure under operating pressure.<br/><br/>
        
        <b>Component:</b> Pipeline Section B-7<br/>
        <b>Location:</b> Subsea, 150m depth<br/>
        <b>Defect Type:</b> General corrosion with cracking<br/>
        <b>Measurements:</b><br/>
        - Wall thickness: 9.1mm (nominal 15mm)<br/>
        - Crack length: 45mm<br/>
        - Corrosion rate: 0.8mm/year<br/><br/>
        
        <b>HIGH PRIORITY REPAIR</b><br/>
        Schedule clamp installation and coating repair within 30 days.
        """
    elif content_type == "high":
        findings_text = """
        <b>HIGH PRIORITY FINDINGS</b><br/><br/>
        
        <b>Component:</b> Tank T-301 - Produced Water<br/>
        <b>Location:</b> Lower deck, starboard<br/>
        <b>Defect Type:</b> Localized pitting<br/>
        <b>Measurements:</b><br/>
        - Wall thickness: 10.2mm (nominal 12mm)<br/>
        - Pit depth: 2.8mm<br/>
        - Affected area: 8.7 cm²<br/>
        - Remaining life: 12-18 months<br/><br/>
        
        <b>ACTION REQUIRED</b><br/>
        Schedule patch repair and protective coating within 60 days.
        Increase inspection frequency to quarterly.<br/><br/>
        
        <b>Component:</b> Heat Exchanger HX-205<br/>
        <b>Location:</b> Process area, level 2<br/>
        <b>Defect Type:</b> Erosion corrosion<br/>
        <b>Measurements:</b><br/>
        - Wall thickness: 4.1mm (nominal 6mm)<br/>
        - Erosion depth: 1.9mm<br/>
        - Flow velocity: 3.2 m/s<br/><br/>
        
        <b>MAINTENANCE REQUIRED</b><br/>
        Replace affected tubes and review flow conditions.
        """
    else:  # normal
        findings_text = """
        <b>INSPECTION FINDINGS - NORMAL CONDITIONS</b><br/><br/>
        
        <b>Component:</b> Storage Tank T-101<br/>
        <b>Location:</b> Main deck, center<br/>
        <b>Condition:</b> Good - Minor surface corrosion<br/>
        <b>Measurements:</b><br/>
        - Wall thickness: 11.8mm (nominal 12mm)<br/>
        - Surface corrosion: <5% of wall<br/>
        - Coating condition: Good<br/><br/>
        
        <b>RECOMMENDATION</b><br/>
        Continue normal operation. Next inspection in 12 months.<br/><br/>
        
        <b>Component:</b> Piping System PS-400<br/>
        <b>Location:</b> Throughout platform<br/>
        <b>Condition:</b> Acceptable - No significant defects<br/>
        <b>Measurements:</b><br/>
        - Wall thickness: Within tolerance<br/>
        - No pitting detected<br/>
        - Protective coating intact<br/><br/>
        
        <b>RECOMMENDATION</b><br/>
        Maintain current inspection schedule. Monitor coating condition.
        """
    
    findings = Paragraph(findings_text, styles['Normal'])
    story.append(findings)
    story.append(Spacer(1, 20))
    
    # Footer
    footer_text = """
    <b>Inspector Certification:</b> NACE Level III, API 570<br/>
    <b>Standards Applied:</b> NACE SP0169, API RP 580<br/>
    <b>Next Inspection:</b> As recommended above<br/>
    <b>Report Generated:</b> Autonomous Corrosion Inspection Agent Demo
    """
    footer = Paragraph(footer_text, styles['Normal'])
    story.append(footer)
    
    doc.build(story)
    print(f"Created {filename}")

if __name__ == "__main__":
    create_inspection_pdf(sys.argv[1], sys.argv[2])
EOF

    # Check if reportlab is installed, if not use a simpler approach
    if python3 -c "import reportlab" 2>/dev/null; then
        python3 /tmp/create_pdf.py "data/samples/$filename" "$content_type"
    else
        echo "  reportlab not available, creating simple text file instead..."
        create_simple_text_file "data/samples/${filename%.pdf}.txt" "$content_type"
    fi
}

# Function to create simple text files if PDF creation fails
create_simple_text_file() {
    local filename=$1
    local content_type=$2
    
    cat > "$filename" << EOF
CORROSION INSPECTION REPORT - $(echo ${content_type} | tr '[:lower:]' '[:upper:]')
================================================

Inspection Date: $(date +%Y-%m-%d)
Inspector: John Smith, Level III
Asset: Offshore Platform Alpha
Location: North Sea, Sector 7
Report ID: INS-$(date +%Y%m%d)-001

FINDINGS:
EOF

    if [ "$content_type" = "critical" ]; then
        cat >> "$filename" << EOF

CRITICAL FINDINGS IDENTIFIED

Component: Pump A12 - Main Seawater Intake
Location: Deck 3, Port Side
Defect Type: Severe pitting corrosion
Measurements:
- Wall thickness: 8.5mm (nominal 12mm)
- Pit depth: 6.2mm
- Affected area: 15.3 cm²
- Remaining life: 3-6 months

IMMEDIATE ACTION REQUIRED
Recommend immediate shutdown and patch repair. Schedule ultrasonic testing within 48 hours.
Safety risk identified due to potential failure under operating pressure.

Component: Pipeline Section B-7
Location: Subsea, 150m depth
Defect Type: General corrosion with cracking
Measurements:
- Wall thickness: 9.1mm (nominal 15mm)
- Crack length: 45mm
- Corrosion rate: 0.8mm/year

HIGH PRIORITY REPAIR
Schedule clamp installation and coating repair within 30 days.
EOF
    elif [ "$content_type" = "high" ]; then
        cat >> "$filename" << EOF

HIGH PRIORITY FINDINGS

Component: Tank T-301 - Produced Water
Location: Lower deck, starboard
Defect Type: Localized pitting
Measurements:
- Wall thickness: 10.2mm (nominal 12mm)
- Pit depth: 2.8mm
- Affected area: 8.7 cm²
- Remaining life: 12-18 months

ACTION REQUIRED
Schedule patch repair and protective coating within 60 days.
Increase inspection frequency to quarterly.

Component: Heat Exchanger HX-205
Location: Process area, level 2
Defect Type: Erosion corrosion
Measurements:
- Wall thickness: 4.1mm (nominal 6mm)
- Erosion depth: 1.9mm
- Flow velocity: 3.2 m/s

MAINTENANCE REQUIRED
Replace affected tubes and review flow conditions.
EOF
    else
        cat >> "$filename" << EOF

INSPECTION FINDINGS - NORMAL CONDITIONS

Component: Storage Tank T-101
Location: Main deck, center
Condition: Good - Minor surface corrosion
Measurements:
- Wall thickness: 11.8mm (nominal 12mm)
- Surface corrosion: <5% of wall
- Coating condition: Good

RECOMMENDATION
Continue normal operation. Next inspection in 12 months.

Component: Piping System PS-400
Location: Throughout platform
Condition: Acceptable - No significant defects
Measurements:
- Wall thickness: Within tolerance
- No pitting detected
- Protective coating intact

RECOMMENDATION
Maintain current inspection schedule. Monitor coating condition.
EOF
    fi

    cat >> "$filename" << EOF

Inspector Certification: NACE Level III, API 570
Standards Applied: NACE SP0169, API RP 580
Next Inspection: As recommended above
Report Generated: Autonomous Corrosion Inspection Agent Demo
EOF

    echo "  Created text file: $filename"
}

# Function to upload files to S3
upload_to_s3() {
    local local_path=$1
    local s3_key=$2
    
    echo "  Uploading to s3://$INSPECTION_BUCKET/$s3_key"
    
    aws s3 cp "$local_path" "s3://$INSPECTION_BUCKET/$s3_key" \
        --metadata "purpose=demo,created=$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
        --region "$AWS_REGION"
    
    if [ $? -eq 0 ]; then
        echo "    ✅ Upload successful"
    else
        echo "    ❌ Upload failed"
        return 1
    fi
}

# Function to create sample images directory structure
create_image_samples() {
    echo "📸 Creating sample corrosion images directory..."
    
    mkdir -p data/samples/corrosion_images
    
    # Create placeholder image descriptions
    cat > data/samples/corrosion_images/README.md << EOF
# Sample Corrosion Images

This directory would contain sample corrosion images for testing.
In a real implementation, these would be:

- High-resolution photos of corrosion defects
- Ultrasonic thickness measurement results
- 3D scan data
- Thermal imaging results

## Sample Image Types:
- pitting_severe_001.jpg - Severe pitting on pump casing
- general_corrosion_002.jpg - General corrosion on pipeline
- coating_failure_003.jpg - Failed protective coating
- crack_propagation_004.jpg - Stress corrosion cracking

For the demo, the PDF text parsing functionality will be used instead.
EOF

    echo "  ✅ Created image samples directory structure"
}

# Main execution
main() {
    echo "🚀 Starting sample data seeding process..."
    
    # Check if AWS CLI is configured
    if ! aws sts get-caller-identity > /dev/null 2>&1; then
        echo "❌ AWS CLI is not configured or credentials are invalid"
        echo "Please run: aws configure"
        exit 1
    fi
    
    # Verify bucket exists
    if ! aws s3api head-bucket --bucket "$INSPECTION_BUCKET" 2>/dev/null; then
        echo "❌ Bucket $INSPECTION_BUCKET does not exist or is not accessible"
        echo "Please run 'make create-buckets' first"
        exit 1
    fi
    
    echo "📄 Creating sample inspection reports..."
    
    # Try to install reportlab for PDF generation
    echo "  Installing PDF generation dependencies..."
    pip install reportlab > /dev/null 2>&1 || echo "  Warning: Could not install reportlab, will use text files"
    
    # Create sample files
    create_sample_pdf "inspection_critical_example.pdf" "critical"
    create_sample_pdf "inspection_high_priority.pdf" "high" 
    create_sample_pdf "inspection_normal_conditions.pdf" "normal"
    
    # Create image samples directory
    create_image_samples
    
    echo ""
    echo "📤 Uploading sample files to S3..."
    
    # Upload PDF files if they exist, otherwise upload text files
    for file in data/samples/inspection_*.pdf; do
        if [ -f "$file" ]; then
            filename=$(basename "$file")
            upload_to_s3 "$file" "samples/$filename"
        fi
    done
    
    # Upload text files as fallback
    for file in data/samples/inspection_*.txt; do
        if [ -f "$file" ]; then
            filename=$(basename "$file")
            upload_to_s3 "$file" "samples/$filename"
        fi
    done
    
    # Create a sample configuration file
    echo "⚙️ Creating sample configuration..."
    
    cat > data/samples/test_config.json << EOF
{
  "test_files": [
    {
      "name": "inspection_critical_example.pdf",
      "expected_findings": 2,
      "expected_severity": ["CRITICAL", "HIGH"],
      "expected_ni_count": 2
    },
    {
      "name": "inspection_high_priority.pdf", 
      "expected_findings": 2,
      "expected_severity": ["HIGH", "HIGH"],
      "expected_ni_count": 2
    },
    {
      "name": "inspection_normal_conditions.pdf",
      "expected_findings": 2,
      "expected_severity": ["LOW", "LOW"],
      "expected_ni_count": 0
    }
  ]
}
EOF
    
    echo "  ✅ Created test configuration"
    
    # Cleanup temporary files
    rm -f /tmp/create_pdf.py
    
    echo ""
    echo "🎉 Sample data seeding completed successfully!"
    echo ""
    echo "📋 Summary:"
    echo "  Sample files created in: data/samples/"
    echo "  Files uploaded to: s3://$INSPECTION_BUCKET/samples/"
    echo "  Test configuration: data/samples/test_config.json"
    echo ""
    echo "Next steps:"
    echo "  1. Run 'make run-api' to start the API server"
    echo "  2. Run 'make run-ui' to start the Streamlit demo"
    echo "  3. Upload one of the sample files through the UI to test the system"
}

# Run main function
main "$@"
