import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import json
from datetime import datetime
import threading
from typing import Dict, List, Optional
from PIL import Image, ImageTk
import io
import base64

class SEOAnalyzer:
    def __init__(self, url: str):
        self.url = url
        self.soup = None
        self.response = None
        
    def fetch_page(self) -> bool:
        """Fetch the webpage content"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            self.response = requests.get(self.url, headers=headers, timeout=10)
            self.response.raise_for_status()
            
            # Parse HTML
            self.soup = BeautifulSoup(self.response.text, 'html.parser')
            return True
            
        except requests.exceptions.RequestException as e:
            raise Exception(f"Error fetching URL: {e}")
    
    def analyze_title(self) -> Dict:
        """Analyze page title"""
        title_tag = self.soup.find('title')
        title_text = title_tag.get_text().strip() if title_tag else ""
        
        analysis = {
            'exists': bool(title_tag),
            'text': title_text,
            'length': len(title_text),
            'issues': []
        }
        
        if not title_text:
            analysis['issues'].append("Missing title tag")
        elif len(title_text) < 30:
            analysis['issues'].append("Title too short (recommended: 30-60 characters)")
        elif len(title_text) > 60:
            analysis['issues'].append("Title too long (recommended: 30-60 characters)")
            
        return analysis
    
    def analyze_meta_description(self) -> Dict:
        """Analyze meta description"""
        meta_desc = self.soup.find('meta', attrs={'name': 'description'})
        desc_text = meta_desc.get('content', '').strip() if meta_desc else ""
        
        analysis = {
            'exists': bool(meta_desc),
            'text': desc_text,
            'length': len(desc_text),
            'issues': []
        }
        
        if not desc_text:
            analysis['issues'].append("Missing meta description")
        elif len(desc_text) < 120:
            analysis['issues'].append("Meta description too short (recommended: 120-160 characters)")
        elif len(desc_text) > 160:
            analysis['issues'].append("Meta description too long (recommended: 120-160 characters)")
            
        return analysis
    
    def analyze_headings(self) -> Dict:
        """Analyze heading structure"""
        headings = {}
        heading_issues = []
        
        for i in range(1, 7):
            tags = self.soup.find_all(f'h{i}')
            headings[f'h{i}'] = {
                'count': len(tags),
                'texts': [tag.get_text().strip() for tag in tags]
            }
        
        # Check for H1
        if headings['h1']['count'] == 0:
            heading_issues.append("Missing H1 tag")
        elif headings['h1']['count'] > 1:
            heading_issues.append("Multiple H1 tags found (should be unique)")
        
        # Check heading hierarchy
        has_content = any(headings[f'h{i}']['count'] > 0 for i in range(2, 7))
        if headings['h1']['count'] > 0 and not has_content:
            heading_issues.append("No subheadings (H2-H6) found")
        
        return {
            'headings': headings,
            'issues': heading_issues
        }
    
    def analyze_meta_tags(self) -> Dict:
        """Analyze various meta tags"""
        meta_tags = {}
        
        # Common meta tags to check
        meta_names = [
            'keywords', 'author', 'robots', 'viewport', 
            'charset', 'language', 'revisit-after'
        ]
        
        for name in meta_names:
            tag = self.soup.find('meta', attrs={'name': name})
            if tag:
                meta_tags[name] = tag.get('content', '')
        
        # Check charset
        charset_tag = self.soup.find('meta', attrs={'charset': True})
        if charset_tag:
            meta_tags['charset'] = charset_tag.get('charset', '')
        
        # Check http-equiv tags
        http_equiv_tags = self.soup.find_all('meta', attrs={'http-equiv': True})
        for tag in http_equiv_tags:
            meta_tags[f"http-equiv-{tag.get('http-equiv')}"] = tag.get('content', '')
        
        return meta_tags
    
    def analyze_open_graph(self) -> Dict:
        """Analyze Open Graph meta tags"""
        og_tags = {}
        og_properties = [
            'og:title', 'og:description', 'og:image', 'og:url', 'og:type',
            'og:site_name', 'og:locale', 'article:author', 'article:published_time'
        ]
        
        for prop in og_properties:
            tag = self.soup.find('meta', attrs={'property': prop})
            if tag:
                og_tags[prop] = tag.get('content', '')
        
        return og_tags
    
    def analyze_twitter_cards(self) -> Dict:
        """Analyze Twitter Card meta tags"""
        twitter_tags = {}
        twitter_names = [
            'twitter:card', 'twitter:site', 'twitter:creator', 'twitter:title',
            'twitter:description', 'twitter:image', 'twitter:url'
        ]
        
        for name in twitter_names:
            tag = self.soup.find('meta', attrs={'name': name})
            if tag:
                twitter_tags[name] = tag.get('content', '')
        
        return twitter_tags
    
    def analyze_images(self) -> Dict:
        """Analyze images for SEO"""
        images = self.soup.find_all('img')
        
        analysis = {
            'total_images': len(images),
            'missing_alt': 0,
            'missing_title': 0,
            'images_data': [],
            'issues': []
        }
        
        for img in images:
            img_src = img.get('src', '')
            if img_src:
                # Convert relative URLs to absolute
                img_url = urljoin(self.url, img_src)
                img_data = {
                    'src': img_url,
                    'alt': img.get('alt', ''),
                    'title': img.get('title', ''),
                    'width': img.get('width', ''),
                    'height': img.get('height', '')
                }
                analysis['images_data'].append(img_data)
            
            if not img.get('alt'):
                analysis['missing_alt'] += 1
            if not img.get('title'):
                analysis['missing_title'] += 1
        
        if analysis['missing_alt'] > 0:
            analysis['issues'].append(f"{analysis['missing_alt']} images missing alt text")
        
        return analysis
    
    def analyze_links(self) -> Dict:
        """Analyze internal and external links"""
        links = self.soup.find_all('a', href=True)
        parsed_url = urlparse(self.url)
        
        analysis = {
            'total_links': len(links),
            'internal_links': 0,
            'external_links': 0,
            'nofollow_links': 0,
            'issues': []
        }
        
        for link in links:
            href = link.get('href')
            
            # Resolve relative URLs
            full_url = urljoin(self.url, href)
            link_domain = urlparse(full_url).netloc or parsed_url.netloc
            
            if link_domain == parsed_url.netloc:
                analysis['internal_links'] += 1
            else:
                analysis['external_links'] += 1
            
            # Check for nofollow
            rel = link.get('rel', [])
            if isinstance(rel, str):
                rel = rel.split()
            if 'nofollow' in rel:
                analysis['nofollow_links'] += 1
        
        return analysis
    
    def analyze_page_performance(self) -> Dict:
        """Analyze basic performance metrics"""
        analysis = {
            'page_size': len(self.response.content),
            'response_time': self.response.elapsed.total_seconds(),
            'status_code': self.response.status_code,
            'issues': []
        }
        
        # Check page size
        if analysis['page_size'] > 3 * 1024 * 1024:  # 3MB
            analysis['issues'].append("Page size is large (>3MB)")
        
        # Check response time
        if analysis['response_time'] > 3:
            analysis['issues'].append("Slow response time (>3 seconds)")
        
        return analysis
    
    def analyze_structured_data(self) -> Dict:
        """Analyze structured data (JSON-LD, microdata)"""
        structured_data = {
            'json_ld': [],
            'microdata': [],
            'issues': []
        }
        
        # Find JSON-LD
        json_scripts = self.soup.find_all('script', type='application/ld+json')
        for script in json_scripts:
            try:
                data = json.loads(script.string)
                structured_data['json_ld'].append(data)
            except json.JSONDecodeError:
                structured_data['issues'].append("Invalid JSON-LD found")
        
        # Find microdata
        microdata_elements = self.soup.find_all(attrs={'itemscope': True})
        for element in microdata_elements:
            item_type = element.get('itemtype', 'Unknown')
            structured_data['microdata'].append(item_type)
        
        return structured_data
    
    def get_favicon(self) -> Optional[str]:
        """Get favicon URL"""
        # Look for various favicon declarations
        favicon_selectors = [
            'link[rel="icon"]',
            'link[rel="shortcut icon"]',
            'link[rel="apple-touch-icon"]'
        ]
        
        for selector in favicon_selectors:
            favicon_tag = self.soup.select_one(selector)
            if favicon_tag and favicon_tag.get('href'):
                return urljoin(self.url, favicon_tag['href'])
        
        # Default favicon location
        return urljoin(self.url, '/favicon.ico')
    
    def generate_report(self) -> Dict:
        """Generate comprehensive SEO report"""
        self.fetch_page()
        
        report = {
            'url': self.url,
            'timestamp': datetime.now().isoformat(),
            'title': self.analyze_title(),
            'meta_description': self.analyze_meta_description(),
            'headings': self.analyze_headings(),
            'meta_tags': self.analyze_meta_tags(),
            'open_graph': self.analyze_open_graph(),
            'twitter_cards': self.analyze_twitter_cards(),
            'images': self.analyze_images(),
            'links': self.analyze_links(),
            'performance': self.analyze_page_performance(),
            'structured_data': self.analyze_structured_data(),
            'favicon': self.get_favicon()
        }
        
        return report


class ColoredText:
    """Helper class for colored text in Tkinter"""
    def __init__(self, text_widget):
        self.text_widget = text_widget
        self.setup_tags()
    
    def setup_tags(self):
        """Setup color tags"""
        self.text_widget.tag_config("success", foreground="#28a745", font=("Arial", 10, "bold"))
        self.text_widget.tag_config("warning", foreground="#ffc107", font=("Arial", 10, "bold"))
        self.text_widget.tag_config("error", foreground="#dc3545", font=("Arial", 10, "bold"))
        self.text_widget.tag_config("info", foreground="#17a2b8", font=("Arial", 10, "bold"))
        self.text_widget.tag_config("header", foreground="#007bff", font=("Arial", 12, "bold"))
        self.text_widget.tag_config("subheader", foreground="#6c757d", font=("Arial", 11, "bold"))
        self.text_widget.tag_config("code", background="#f8f9fa", font=("Courier", 9))
        self.text_widget.tag_config("url", foreground="#007bff", underline=True)
    
    def insert_colored(self, text, tag=None):
        """Insert colored text"""
        if tag:
            start = self.text_widget.index(tk.INSERT)
            self.text_widget.insert(tk.END, text)
            end = self.text_widget.index(tk.INSERT)
            self.text_widget.tag_add(tag, start, end)
        else:
            self.text_widget.insert(tk.END, text)


class PreviewWidget(ttk.Frame):
    """Widget to show Google/Social Media previews"""
    
    def __init__(self, parent, title="Preview"):
        super().__init__(parent)
        self.title = title
        self.setup_ui()
    
    def setup_ui(self):
        """Setup preview UI"""
        header_frame = ttk.Frame(self)
        header_frame.pack(fill=tk.X, padx=5, pady=5)
        
        title_label = ttk.Label(header_frame, text=self.title, font=("Arial", 12, "bold"))
        title_label.pack(side=tk.LEFT)
        
        preview_frame = ttk.Frame(self, relief="solid", borderwidth=1)
        preview_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.content_frame = ttk.Frame(preview_frame)
        self.content_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def clear(self):
        """Clear preview content"""
        for widget in self.content_frame.winfo_children():
            widget.destroy()

class FacebookPreview(PreviewWidget):
    """Facebook share preview"""
    
    def __init__(self, parent, report_ref=None):
        super().__init__(parent, "📘 Facebook Share Preview")
        self.report_ref = report_ref  # Reference to the report for updating
        self.current_image_data = None  # Store base64 or file path for updated image
    
    def update_preview(self, report):
        """Update Facebook preview with report data"""
        self.clear()
        self.report_ref = report  # Update report reference
        
        og_tags = report['open_graph']
        
        # Image display
        img_frame = ttk.Frame(self.content_frame, relief="solid", borderwidth=1)
        img_frame.pack(fill=tk.X, pady=(0, 10))
        
        img_url = og_tags.get('og:image')
        self.current_image_data = img_url  # Store original image URL
        
        try:
            if img_url:
                response = requests.get(img_url, timeout=5)
                response.raise_for_status()
                img = Image.open(io.BytesIO(response.content))
                img.thumbnail((200, 100))  # Resize for preview
                photo = ImageTk.PhotoImage(img)
                
                img_label = ttk.Label(img_frame, image=photo)
                img_label.image = photo  # Keep a reference
                img_label.pack(expand=True)
            else:
                img_label = ttk.Label(img_frame, text="📷 No og:image detected", 
                                     font=("Arial", 9), foreground="#65676b")
                img_label.pack(expand=True)
        except Exception as e:
            img_label = ttk.Label(img_frame, text=f"📷 Failed to load image: {str(e)}", 
                                 font=("Arial", 9), foreground="#dc3545")
            img_label.pack(expand=True)
        
        # Update image button
        update_btn = ttk.Button(img_frame, text="Update Image", 
                               command=lambda: self.update_image(report))
        update_btn.pack(pady=5)
        
        # Title
        title_text = og_tags.get('og:title') or report['title']['text'] or "No title"
        title_label = ttk.Label(self.content_frame, text=title_text,
                               font=("Arial", 11, "bold"), foreground="#1d2129")
        title_label.pack(anchor=tk.W)
        
        # Description
        desc_text = og_tags.get('og:description') or report['meta_description']['text'] or "No description"
        desc_label = ttk.Label(self.content_frame, text=desc_text[:200] + "..." if len(desc_text) > 200 else desc_text,
                              font=("Arial", 9), foreground="#65676b", wraplength=350)
        desc_label.pack(anchor=tk.W, pady=(5, 0))
        
        # URL
        display_url = og_tags.get('og:url') or report['url']
        parsed_url = urlparse(display_url)
        url_label = ttk.Label(self.content_frame, text=parsed_url.netloc.upper(),
                             font=("Arial", 8), foreground="#90949c")
        url_label.pack(anchor=tk.W, pady=(5, 0))
    
    def update_image(self, report):
        """Allow user to upload a new image for the preview"""
        file_path = filedialog.askopenfilename(
            filetypes=[("Image files", "*.png *.jpg *.jpeg *.gif"), ("All files", "*.*")]
        )
        if file_path:
            try:
                # Load and display new image
                img = Image.open(file_path)
                img.thumbnail((200, 100))
                photo = ImageTk.PhotoImage(img)
                
                # Update the image display
                self.clear()
                img_frame = ttk.Frame(self.content_frame, relief="solid", borderwidth=1)
                img_frame.pack(fill=tk.X, pady=(0, 10))
                
                img_label = ttk.Label(img_frame, image=photo)
                img_label.image = photo
                img_label.pack(expand=True)
                
                # Re-add update button
                update_btn = ttk.Button(img_frame, text="Update Image", 
                                      command=lambda: self.update_image(report))
                update_btn.pack(pady=5)
                
                # Re-add other preview elements
                og_tags = report['open_graph']
                title_text = og_tags.get('og:title') or report['title']['text'] or "No title"
                title_label = ttk.Label(self.content_frame, text=title_text,
                                       font=("Arial", 11, "bold"), foreground="#1d2129")
                title_label.pack(anchor=tk.W)
                
                desc_text = og_tags.get('og:description') or report['meta_description']['text'] or "No description"
                desc_label = ttk.Label(self.content_frame, text=desc_text[:200] + "..." if len(desc_text) > 200 else desc_text,
                                      font=("Arial", 9), foreground="#65676b", wraplength=350)
                desc_label.pack(anchor=tk.W, pady=(5, 0))
                
                display_url = og_tags.get('og:url') or report['url']
                parsed_url = urlparse(display_url)
                url_label = ttk.Label(self.content_frame, text=parsed_url.netloc.upper(),
                                     font=("Arial", 8), foreground="#90949c")
                url_label.pack(anchor=tk.W, pady=(5, 0))
                
                # Convert image to base64 and update report
                with open(file_path, "rb") as image_file:
                    self.current_image_data = base64.b64encode(image_file.read()).decode('utf-8')
                report['open_graph']['og:image'] = f"data:image/jpeg;base64,{self.current_image_data}"
                
                messagebox.showinfo("Success", "Image updated successfully")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load image: {str(e)}")
class GooglePreview(PreviewWidget):
    """Google search result preview"""
    
    def __init__(self, parent):
        super().__init__(parent, "🔍 Google Search Preview")
    
    def update_preview(self, report):
        """Update Google preview with report data"""
        self.clear()
        
        # URL
        url_label = ttk.Label(self.content_frame, text=report['url'], 
                             foreground="#006621", font=("Arial", 10))
        url_label.pack(anchor=tk.W)
        
        # Title (clickable link style)
        title_text = report['title']['text'] or "Untitled Page"
        title_label = ttk.Label(self.content_frame, text=title_text,
                               foreground="#1a0dab", font=("Arial", 12, "bold"))
        title_label.pack(anchor=tk.W, pady=(5, 0))
        
        # Meta description
        desc_text = report['meta_description']['text'] or "No meta description available"
        desc_label = ttk.Label(self.content_frame, text=desc_text[:160] + "..." if len(desc_text) > 160 else desc_text,
                              foreground="#545454", font=("Arial", 10), wraplength=400)
        desc_label.pack(anchor=tk.W, pady=(5, 0))
        
        # Additional info
        info_text = f"Analyzed: {datetime.now().strftime('%b %d, %Y')}"
        info_label = ttk.Label(self.content_frame, text=info_text,
                              foreground="#70757a", font=("Arial", 9))
        info_label.pack(anchor=tk.W, pady=(10, 0))
    
class TwitterPreview(PreviewWidget):
    """Twitter card preview"""
    
    def __init__(self, parent, report_ref=None):
        super().__init__(parent, "🐦 Twitter Card Preview")
        self.report_ref = report_ref
        self.current_image_data = None
    
    def update_preview(self, report):
        """Update Twitter preview with report data"""
        self.clear()
        self.report_ref = report
        
        twitter_tags = report['twitter_cards']
        card_type = twitter_tags.get('twitter:card', 'summary')
        
        # Image display
        img_frame = ttk.Frame(self.content_frame, relief="solid", borderwidth=1)
        img_frame.pack(fill=tk.X, pady=(0, 10))
        
        img_url = twitter_tags.get('twitter:image')
        self.current_image_data = img_url
        
        try:
            if img_url:
                response = requests.get(img_url, timeout=5)
                response.raise_for_status()
                img = Image.open(io.BytesIO(response.content))
                img.thumbnail((200, 100))
                photo = ImageTk.PhotoImage(img)
                
                img_label = ttk.Label(img_frame, image=photo)
                img_label.image = photo
                img_label.pack(expand=True)
            else:
                img_label = ttk.Label(img_frame, text="📷 No twitter:image detected", 
                                     font=("Arial", 9), foreground="#536471")
                img_label.pack(expand=True)
        except Exception as e:
            img_label = ttk.Label(img_frame, text=f"📷 Failed to load image: {str(e)}", 
                                 font=("Arial", 9), foreground="#dc3545")
            img_label.pack(expand=True)
        
        # Update image button
        update_btn = ttk.Button(img_frame, text="Update Image", 
                               command=lambda: self.update_image(report))
        update_btn.pack(pady=5)
        
        # Title
        title_text = twitter_tags.get('twitter:title') or report['title']['text'] or "No title"
        title_label = ttk.Label(self.content_frame, text=title_text,
                               font=("Arial", 10, "bold"), foreground="#0f1419")
        title_label.pack(anchor=tk.W)
        
        # Description
        desc_text = twitter_tags.get('twitter:description') or report['meta_description']['text'] or "No description"
        desc_label = ttk.Label(self.content_frame, text=desc_text[:200] + "..." if len(desc_text) > 200 else desc_text,
                              font=("Arial", 9), foreground="#536471", wraplength=350)
        desc_label.pack(anchor=tk.W, pady=(5, 0))
        
        # Site info
        site_info = twitter_tags.get('twitter:site', '') or urlparse(report['url']).netloc
        if site_info:
            site_label = ttk.Label(self.content_frame, text=f"From {site_info}",
                                  font=("Arial", 8), foreground="#71767b")
            site_label.pack(anchor=tk.W, pady=(5, 0))
    
    def update_image(self, report):
        """Allow user to upload a new image for the preview"""
        file_path = filedialog.askopenfilename(
            filetypes=[("Image files", "*.png *.jpg *.jpeg *.gif"), ("All files", "*.*")]
        )
        if file_path:
            try:
                img = Image.open(file_path)
                img.thumbnail((200, 100))
                photo = ImageTk.PhotoImage(img)
                
                self.clear()
                img_frame = ttk.Frame(self.content_frame, relief="solid", borderwidth=1)
                img_frame.pack(fill=tk.X, pady=(0, 10))
                
                img_label = ttk.Label(img_frame, image=photo)
                img_label.image = photo
                img_label.pack(expand=True)
                
                update_btn = ttk.Button(img_frame, text="Update Image", 
                                      command=lambda: self.update_image(report))
                update_btn.pack(pady=5)
                
                twitter_tags = report['twitter_cards']
                title_text = twitter_tags.get('twitter:title') or report['title']['text'] or "No title"
                title_label = ttk.Label(self.content_frame, text=title_text,
                                       font=("Arial", 10, "bold"), foreground="#0f1419")
                title_label.pack(anchor=tk.W)
                
                desc_text = twitter_tags.get('twitter:description') or report['meta_description']['text'] or "No description"
                desc_label = ttk.Label(self.content_frame, text=desc_text[:200] + "..." if len(desc_text) > 200 else desc_text,
                                      font=("Arial", 9), foreground="#536471", wraplength=350)
                desc_label.pack(anchor=tk.W, pady=(5, 0))
                
                site_info = twitter_tags.get('twitter:site', '') or urlparse(report['url']).netloc
                if site_info:
                    site_label = ttk.Label(self.content_frame, text=f"From {site_info}",
                                          font=("Arial", 8), foreground="#71767b")
                    site_label.pack(anchor=tk.W, pady=(5, 0))
                
                with open(file_path, "rb") as image_file:
                    self.current_image_data = base64.b64encode(image_file.read()).decode('utf-8')
                report['twitter_cards']['twitter:image'] = f"data:image/jpeg;base64,{self.current_image_data}"
                
                messagebox.showinfo("Success", "Image updated successfully")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load image: {str(e)}")

class SEOAnalyzerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Enhanced SEO Analyzer")
        self.root.geometry("1200x800")
        self.root.resizable(True, True)
        
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        self.create_widgets()
        
    def create_widgets(self):
        """Create and layout GUI widgets"""
        
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(2, weight=1)
        
        # URL Input Section
        url_frame = ttk.LabelFrame(main_frame, text="Website URL", padding="10")
        url_frame.grid(row=0, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        url_frame.columnconfigure(1, weight=1)
        
        ttk.Label(url_frame, text="URL:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        
        self.url_var = tk.StringVar(value="http://localhost:3000")
        self.url_entry = ttk.Entry(url_frame, textvariable=self.url_var, font=("Arial", 10))
        self.url_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 10))
        
        self.analyze_btn = ttk.Button(url_frame, text="🔍 Analyze SEO", command=self.start_analysis)
        self.analyze_btn.grid(row=0, column=2, sticky=tk.W)
        
        # Progress bar
        self.progress = ttk.Progressbar(url_frame, mode='indeterminate')
        self.progress.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(10, 0))
        
        # Control buttons frame
        control_frame = ttk.Frame(main_frame)
        control_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.save_btn = ttk.Button(control_frame, text="💾 Save Report", command=self.save_report, state='disabled')
        self.save_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.clear_btn = ttk.Button(control_frame, text="🗑️ Clear Results", command=self.clear_results)
        self.clear_btn.pack(side=tk.LEFT)
        
        # Results area with notebook tabs
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Overview tab
        self.overview_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.overview_frame, text="📊 Overview")
        
        self.overview_text = scrolledtext.ScrolledText(self.overview_frame, wrap=tk.WORD, height=30)
        self.overview_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.overview_colored = ColoredText(self.overview_text)
        
        # Preview tab
        self.preview_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.preview_frame, text="👁️ Preview")
        
        # Create preview widgets
        preview_canvas = tk.Canvas(self.preview_frame)
        preview_scrollbar = ttk.Scrollbar(self.preview_frame, orient="vertical", command=preview_canvas.yview)
        preview_content = ttk.Frame(preview_canvas)
        
        preview_content.bind("<Configure>", lambda e: preview_canvas.configure(scrollregion=preview_canvas.bbox("all")))
        
        preview_canvas.create_window((0, 0), window=preview_content, anchor="nw")
        preview_canvas.configure(yscrollcommand=preview_scrollbar.set)
        
        preview_canvas.pack(side="left", fill="both", expand=True)
        preview_scrollbar.pack(side="right", fill="y")
        
        # Preview widgets
        self.google_preview = GooglePreview(preview_content)
        self.google_preview.pack(fill=tk.X, padx=10, pady=5)
        
        self.facebook_preview = FacebookPreview(preview_content, None)
        self.facebook_preview.pack(fill=tk.X, padx=10, pady=5)
        
        self.twitter_preview = TwitterPreview(preview_content, None)
        self.twitter_preview.pack(fill=tk.X, padx=10, pady=5)
        
        # Details tab
        self.details_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.details_frame, text="🔍 Details")
        
        self.details_text = scrolledtext.ScrolledText(self.details_frame, wrap=tk.WORD, height=30)
        self.details_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.details_colored = ColoredText(self.details_text)
        
        # Images tab
        self.images_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.images_frame, text="🖼️ Images")
        
        # Create images display
        images_canvas = tk.Canvas(self.images_frame)
        images_scrollbar = ttk.Scrollbar(self.images_frame, orient="vertical", command=images_canvas.yview)
        self.images_content = ttk.Frame(images_canvas)
        
        self.images_content.bind("<Configure>", lambda e: images_canvas.configure(scrollregion=images_canvas.bbox("all")))
        
        images_canvas.create_window((0, 0), window=self.images_content, anchor="nw")
        images_canvas.configure(yscrollcommand=images_scrollbar.set)
        
        images_canvas.pack(side="left", fill="both", expand=True)
        images_scrollbar.pack(side="right", fill="y")
        
        # Issues tab
        self.issues_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.issues_frame, text="⚠️ Issues")
        
        self.issues_text = scrolledtext.ScrolledText(self.issues_frame, wrap=tk.WORD, height=30)
        self.issues_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.issues_colored = ColoredText(self.issues_text)
        
        # Store report data
        self.current_report = None
        
        # Bind Enter key to URL entry
        self.url_entry.bind('<Return>', lambda e: self.start_analysis())
        
    def validate_url(self, url):
        """Validate and format URL"""
        if not url:
            raise ValueError("Please enter a URL")
        
        # Add http:// if no protocol specified
        if not url.startswith(('http://', 'https://')):
            url = 'http://' + url
        
        return url
    
    def start_analysis(self):
        """Start SEO analysis in a separate thread"""
        try:
            url = self.validate_url(self.url_var.get().strip())
            self.url_var.set(url)
            
            # Disable button and show progress
            self.analyze_btn.config(state='disabled')
            self.progress.start(10)
            
            # Start analysis in background thread
            thread = threading.Thread(target=self.perform_analysis, args=(url,))
            thread.daemon = True
            thread.start()
            
        except ValueError as e:
            messagebox.showerror("Invalid URL", str(e))
    
    def perform_analysis(self, url):
        """Perform SEO analysis"""
        try:
            analyzer = SEOAnalyzer(url)
            report = analyzer.generate_report()
            
            # Update GUI in main thread
            self.root.after(0, self.display_results, report)
            
        except Exception as e:
            # Show error in main thread
            self.root.after(0, self.show_error, str(e))
    
    def display_results(self, report):
        """Display analysis results"""
        self.current_report = report
        
        # Stop progress bar and re-enable button
        self.progress.stop()
        self.analyze_btn.config(state='normal')
        self.save_btn.config(state='normal')
        
        # Clear existing results
        self.clear_results()
        
        # Display all tabs
        self.display_overview(report)
        self.display_previews(report)
        self.display_details(report)
        self.display_images(report)
        self.display_issues(report)
    
    def display_overview(self, report):
        self.overview_colored.insert_colored("🔍 SEO ANALYSIS OVERVIEW\n", "header")
        self.overview_colored.insert_colored("=" * 50 + "\n\n", "info")
        
        self.overview_colored.insert_colored("URL: ", "subheader")
        self.overview_colored.insert_colored(f"{report['url']}\n", "url")
        self.overview_colored.insert_colored(f"Analysis Date: {report['timestamp']}\n\n", "info")
        
        # Title analysis
        title = report['title']
        status_emoji = "✅" if not title['issues'] else "❌"
        status_color = "success" if not title['issues'] else "error"
        
        self.overview_colored.insert_colored("Page Title: ", "subheader")
        self.overview_colored.insert_colored(f"{status_emoji} {title['text']} ", status_color)
        self.overview_colored.insert_colored(f"({title['length']} characters)\n")
        
        if title['issues']:
            for issue in title['issues']:
                self.overview_colored.insert_colored(f"  ⚠️ {issue}\n", "warning")
        self.overview_colored.insert_colored("\n")
        
        # Meta Description
        meta_desc = report['meta_description']
        status_emoji = "✅" if not meta_desc['issues'] else "❌"
        status_color = "success" if not meta_desc['issues'] else "error"
        
        self.overview_colored.insert_colored("Meta Description: ", "subheader")
        self.overview_colored.insert_colored(f"{status_emoji} ", status_color)
        self.overview_colored.insert_colored(f"{'Present' if meta_desc['exists'] else 'Missing'} ")
        self.overview_colored.insert_colored(f"({meta_desc['length']} characters)\n")
        
        if meta_desc['issues']:
            for issue in meta_desc['issues']:
                self.overview_colored.insert_colored(f"  ⚠️ {issue}\n", "warning")
        self.overview_colored.insert_colored("\n")
        
        # Headings
        headings = report['headings']
        status_emoji = "✅" if not headings['issues'] else "❌"
        status_color = "success" if not headings['issues'] else "error"
        
        self.overview_colored.insert_colored("Headings: ", "subheader")
        self.overview_colored.insert_colored(f"{status_emoji} ", status_color)
        self.overview_colored.insert_colored(f"H1: {headings['headings']['h1']['count']}, ")
        self.overview_colored.insert_colored(f"H2: {headings['headings']['h2']['count']}\n")
        
        if headings['issues']:
            for issue in headings['issues']:
                self.overview_colored.insert_colored(f"  ⚠️ {issue}\n", "warning")
        self.overview_colored.insert_colored("\n")
        
        # Images
        images = report['images']
        status_emoji = "✅" if not images['issues'] else "❌"
        status_color = "success" if not images['issues'] else "error"
        
        self.overview_colored.insert_colored("Images: ", "subheader")
        self.overview_colored.insert_colored(f"{status_emoji} {images['total_images']} images, ", status_color)
        self.overview_colored.insert_colored(f"{images['missing_alt']} missing alt text\n")
        
        if images['issues']:
            for issue in images['issues']:
                self.overview_colored.insert_colored(f"  ⚠️ {issue}\n", "warning")

    def display_details(self, report):
        """Display detailed analysis results"""
        self.details_colored.insert_colored("🔍 DETAILED SEO ANALYSIS\n", "header")
        self.details_colored.insert_colored("=" * 50 + "\n\n", "info")
        
        # Meta Tags
        self.details_colored.insert_colored("Meta Tags:\n", "subheader")
        for key, value in report['meta_tags'].items():
            self.details_colored.insert_colored(f"  {key}: {value}\n")
        self.details_colored.insert_colored("\n")
        
        # Open Graph Tags
        self.details_colored.insert_colored("Open Graph Tags:\n", "subheader")
        for key, value in report['open_graph'].items():
            self.details_colored.insert_colored(f"  {key}: {value}\n")
        self.details_colored.insert_colored("\n")
        
        # Twitter Cards
        self.details_colored.insert_colored("Twitter Cards:\n", "subheader")
        for key, value in report['twitter_cards'].items():
            self.details_colored.insert_colored(f"  {key}: {value}\n")
        self.details_colored.insert_colored("\n")
        
        # Links
        links = report['links']
        self.details_colored.insert_colored("Links Analysis:\n", "subheader")
        self.details_colored.insert_colored(f"  Total Links: {links['total_links']}\n")
        self.details_colored.insert_colored(f"  Internal Links: {links['internal_links']}\n")
        self.details_colored.insert_colored(f"  External Links: {links['external_links']}\n")
        self.details_colored.insert_colored(f"  Nofollow Links: {links['nofollow_links']}\n")
        self.details_colored.insert_colored("\n")
        
        # Performance
        perf = report['performance']
        self.details_colored.insert_colored("Performance Metrics:\n", "subheader")
        self.details_colored.insert_colored(f"  Page Size: {perf['page_size'] / 1024:.2f} KB\n")
        self.details_colored.insert_colored(f"  Response Time: {perf['response_time']:.2f} seconds\n")
        self.details_colored.insert_colored(f"  Status Code: {perf['status_code']}\n")
        
        if perf['issues']:
            for issue in perf['issues']:
                self.details_colored.insert_colored(f"  ⚠️ {issue}\n", "warning")
        self.details_colored.insert_colored("\n")
        
        # Structured Data
        struct_data = report['structured_data']
        self.details_colored.insert_colored("Structured Data:\n", "subheader")
        self.details_colored.insert_colored(f"  JSON-LD Items: {len(struct_data['json_ld'])}\n")
        self.details_colored.insert_colored(f"  Microdata Items: {len(struct_data['microdata'])}\n")
        
        if struct_data['issues']:
            for issue in struct_data['issues']:
                self.details_colored.insert_colored(f"  ⚠️ {issue}\n", "warning")

    def display_images(self, report):
        """Display image analysis results"""
        for widget in self.images_content.winfo_children():
            widget.destroy()
        
        images = report['images']
        ttk.Label(self.images_content, text="🖼️ Image Analysis", font=("Arial", 12, "bold")).pack(anchor=tk.W, pady=5)
        
        for img_data in images['images_data']:
            frame = ttk.Frame(self.images_content)
            frame.pack(fill=tk.X, padx=5, pady=5)
            
            # Try to load and display thumbnail
            try:
                response = requests.get(img_data['src'], timeout=5)
                img = Image.open(io.BytesIO(response.content))
                img.thumbnail((100, 100))
                photo = ImageTk.PhotoImage(img)
                
                img_label = ttk.Label(frame, image=photo)
                img_label.image = photo  # Keep a reference
                img_label.pack(side=tk.LEFT, padx=5)
            except:
                img_label = ttk.Label(frame, text="[Image not available]")
                img_label.pack(side=tk.LEFT, padx=5)
            
            # Image details
            details_frame = ttk.Frame(frame)
            details_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)
            
            ttk.Label(details_frame, text=f"URL: {img_data['src']}", wraplength=300).pack(anchor=tk.W)
            ttk.Label(details_frame, text=f"Alt: {img_data['alt'] or 'Missing'}").pack(anchor=tk.W)
            ttk.Label(details_frame, text=f"Title: {img_data['title'] or 'Missing'}").pack(anchor=tk.W)
            ttk.Label(details_frame, text=f"Dimensions: {img_data['width'] or 'N/A'}x{img_data['height'] or 'N/A'}").pack(anchor=tk.W)

    def display_issues(self, report):
        """Display all SEO issues"""
        self.issues_colored.insert_colored("⚠️ SEO ISSUES\n", "header")
        self.issues_colored.insert_colored("=" * 50 + "\n\n", "info")
        
        issues_found = False
        
        # Collect all issues
        for section in ['title', 'meta_description', 'headings', 'images', 'links', 'performance', 'structured_data']:
            if report[section].get('issues'):
                issues_found = True
                self.issues_colored.insert_colored(f"{section.replace('_', ' ').title()}:\n", "subheader")
                for issue in report[section]['issues']:
                    self.issues_colored.insert_colored(f"  ⚠️ {issue}\n", "warning")
                self.issues_colored.insert_colored("\n")
        
        if not issues_found:
            self.issues_colored.insert_colored("✅ No SEO issues found!\n", "success")

    def display_previews(self, report):
        """Update preview widgets"""
        self.google_preview.update_preview(report)
        self.facebook_preview.update_preview(report)
        self.twitter_preview.update_preview(report)

    def save_report(self):
        """Save analysis report to JSON file"""
        if not self.current_report:
            messagebox.showwarning("No Report", "No analysis report available to save")
            return
        
        file_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(self.current_report, f, indent=2)
                messagebox.showinfo("Success", "Report saved successfully")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save report: {str(e)}")

    def clear_results(self):
        """Clear all results"""
        self.overview_text.delete(1.0, tk.END)
        self.details_text.delete(1.0, tk.END)
        self.issues_text.delete(1.0, tk.END)
        for widget in self.images_content.winfo_children():
            widget.destroy()
        self.current_report = None
        self.save_btn.config(state='disabled')

    def show_error(self, error_message):
        """Show error message and reset UI"""
        self.progress.stop()
        self.analyze_btn.config(state='normal')
        messagebox.showerror("Analysis Error", error_message)
        
if __name__ == "__main__":
    root = tk.Tk()
    app = SEOAnalyzerGUI(root)
    root.mainloop()

    