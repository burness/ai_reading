const API_BASE_URL = 'http://localhost:5001/api';
const DEFAULT_TIMEOUT = 30000; // 30 seconds default timeout

class API {
    static async request(endpoint, options = {}) {
        const url = `${API_BASE_URL}${endpoint}`;
        const timeout = options.timeout || DEFAULT_TIMEOUT;
        
        const defaultOptions = {
            headers: {
                'Content-Type': 'application/json',
            },
        };
        
        if (options.body && typeof options.body === 'object') {
            options.body = JSON.stringify(options.body);
        }
        
        const finalOptions = { ...defaultOptions, ...options };
        
        // Create AbortController for timeout
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), timeout);
        
        try {
            finalOptions.signal = controller.signal;
            const response = await fetch(url, finalOptions);
            clearTimeout(timeoutId);
            
            const data = await response.json();
            
            if (!response.ok) {
                throw new Error(data.error || `HTTP error! status: ${response.status}`);
            }
            
            return data;
        } catch (error) {
            clearTimeout(timeoutId);
            
            if (error.name === 'AbortError') {
                throw new Error(`Request timeout after ${timeout}ms`);
            }
            
            console.error('API Error:', error);
            throw error;
        }
    }

    static async searchPapers(query, maxResults = 10, sortBy = 'relevance', sortOrder = 'descending') {
        const params = new URLSearchParams({
            query,
            max_results: maxResults,
            sort_by: sortBy,
            sort_order: sortOrder
        });
        return this.request(`/papers/search?${params}`);
    }

    static async searchByAuthor(author, maxResults = 10, sortBy = 'lastUpdatedDate', sortOrder = 'descending') {
        const params = new URLSearchParams({
            author,
            max_results: maxResults,
            sort_by: sortBy,
            sort_order: sortOrder
        });
        return this.request(`/papers/search/author?${params}`);
    }

    static async searchByTitle(title, maxResults = 10, sortBy = 'lastUpdatedDate', sortOrder = 'descending') {
        const params = new URLSearchParams({
            title,
            max_results: maxResults,
            sort_by: sortBy,
            sort_order: sortOrder
        });
        return this.request(`/papers/search/title?${params}`);
    }

    static async searchByCategory(category, maxResults = 10, sortBy = 'lastUpdatedDate', sortOrder = 'descending') {
        const params = new URLSearchParams({
            category,
            max_results: maxResults,
            sort_by: sortBy,
            sort_order: sortOrder
        });
        return this.request(`/papers/search/category?${params}`);
    }

    static async getPaperDetails(arxivId) {
        return this.request(`/papers/${arxivId}`);
    }

    static async downloadPaper(arxivId) {
        return this.request(`/papers/download/${arxivId}`, { method: 'POST' });
    }

    static async batchDownloadPapers(arxivIds) {
        return this.request('/papers/download/batch', {
            method: 'POST',
            body: { arxiv_ids: arxivIds }
        });
    }

    static async getDownloadedPapers() {
        return this.request('/papers/downloaded');
    }

    static async getPaperMetadata(arxivId) {
        return this.request(`/papers/metadata/${arxivId}`);
    }

    static async savePaperMetadata(arxivId) {
        return this.request(`/papers/metadata/${arxivId}/save`, { method: 'POST' });
    }

    static async translateText(text, sourceLang = null, targetLang = null) {
        const body = { text };
        if (sourceLang) body.source_lang = sourceLang;
        if (targetLang) body.target_lang = targetLang;
        
        return this.request('/translation/translate', {
            method: 'POST',
            body
        });
    }

    static async batchTranslate(texts, sourceLang = null, targetLang = null) {
        const body = { texts };
        if (sourceLang) body.source_lang = sourceLang;
        if (targetLang) body.target_lang = targetLang;
        
        return this.request('/translation/translate/batch', {
            method: 'POST',
            body
        });
    }

    static async getSupportedLanguages() {
        return this.request('/translation/languages');
    }

    static async clearTranslationCache() {
        return this.request('/translation/cache/clear', { method: 'POST' });
    }

    static async detectLanguage(text) {
        return this.request('/translation/detect-language', {
            method: 'POST',
            body: { text }
        });
    }

    static async translatePaper(arxivId, sourceLang = 'en', targetLang = 'zh', apiConfig = null) {
        const body = {
            source_lang: sourceLang,
            target_lang: targetLang
        };

        // Include API configuration if provided
        if (apiConfig) {
            if (apiConfig.apiKey) body.api_key = apiConfig.apiKey;
            if (apiConfig.model) body.model = apiConfig.model;
            if (apiConfig.baseUrl) body.base_url = apiConfig.baseUrl;
        }

        return this.request(`/translation/translate-paper/${arxivId}`, {
            method: 'POST',
            body
        });
    }

    static async createPaper(paperData) {
        return this.request('/management/papers', {
            method: 'POST',
            body: paperData
        });
    }

    static async getPapers(limit = 100, offset = 0) {
        const params = new URLSearchParams({ limit, offset });
        return this.request(`/management/papers?${params}`);
    }

    static async getPaper(paperId) {
        return this.request(`/management/papers/${paperId}`);
    }

    static async updatePaper(paperId, paperData) {
        return this.request(`/management/papers/${paperId}`, {
            method: 'PUT',
            body: paperData
        });
    }

    static async deletePaper(paperId) {
        return this.request(`/management/papers/${paperId}`, {
            method: 'DELETE'
        });
    }

    static async searchManagedPapers(params = {}) {
        const searchParams = new URLSearchParams();
        if (params.query) searchParams.append('query', params.query);
        if (params.title) searchParams.append('title', params.title);
        if (params.author) searchParams.append('author', params.author);
        if (params.tags && Array.isArray(params.tags)) {
            params.tags.forEach(tag => searchParams.append('tags', tag));
        }
        if (params.limit) searchParams.append('limit', params.limit);
        
        return this.request(`/management/papers/search?${searchParams}`);
    }

    static async getAllTags() {
        return this.request('/management/papers/tags');
    }

    static async filterByTags(tags, limit = 100) {
        const params = new URLSearchParams();
        tags.forEach(tag => params.append('tags', tag));
        params.append('limit', limit);
        return this.request(`/management/papers/filter/tags?${params}`);
    }

    static async getPaperByArxivId(arxivId) {
        return this.request(`/management/papers/arxiv/${arxivId}`);
    }

    static async uploadFile(file) {
        const formData = new FormData();
        formData.append('file', file);
        
        const response = await fetch(`${API_BASE_URL}/files/upload`, {
            method: 'POST',
            body: formData
        });
        
        return response.json();
    }

    static async uploadPDF(file) {
        const formData = new FormData();
        formData.append('file', file);
        
        const response = await fetch(`${API_BASE_URL}/files/upload/pdf`, {
            method: 'POST',
            body: formData
        });
        
        return response.json();
    }

    static async parsePDF(pdfPath) {
        return this.request('/files/parse/pdf', {
            method: 'POST',
            body: { pdf_path: pdfPath }
        });
    }

    static async convertPDFToMarkdown(pdfPath, outputPath = null, includeTables = false) {
        const body = { pdf_path: pdfPath, include_tables: includeTables };
        if (outputPath) body.output_path = outputPath;
        
        return this.request('/files/convert/pdf-to-markdown', {
            method: 'POST',
            body
        });
    }

    static async extractImages(pdfPath) {
        return this.request('/files/extract/images', {
            method: 'POST',
            body: { pdf_path: pdfPath }
        });
    }

    static async extractTables(pdfPath) {
        return this.request('/files/extract/tables', {
            method: 'POST',
            body: { pdf_path: pdfPath }
        });
    }

    static async getFileInfo(path) {
        const params = new URLSearchParams({ path });
        return this.request(`/files/info?${params}`);
    }

    static async healthCheck() {
        const response = await fetch('http://localhost:5001/health');
        return response.json();
    }

    static async checkLatexSource(arxivId) {
        return this.request(`/papers/latex/check/${arxivId}`);
    }

    static async downloadLatex(arxivId) {
        return this.request(`/papers/latex/download/${arxivId}`, { method: 'POST' });
    }

    static async parseLatex(latexPath) {
        return this.request(`/translation/parse-latex/${latexPath}`);
    }

    static async translateLatex(latexPath, sourceLang = 'en', targetLang = 'zh', apiConfig = null) {
        const body = {
            source_lang: sourceLang,
            target_lang: targetLang
        };

        if (apiConfig) {
            if (apiConfig.apiKey) body.api_key = apiConfig.apiKey;
            if (apiConfig.model) body.model = apiConfig.model;
            if (apiConfig.baseUrl) body.base_url = apiConfig.baseUrl;
        }

        return this.request(`/translation/translate-latex/${latexPath}`, {
            method: 'POST',
            body
        });
    }

    static async generateSummary(text, summaryType = 'comprehensive', language = 'zh') {
        const body = {
            text,
            summary_type: summaryType,
            language
        };
        
        return this.request('/summary/generate', {
            method: 'POST',
            body
        });
    }

    static async getSupportedSummaryTypes() {
        return this.request('/summary/summary-types');
    }

    static async clearSummaryCache() {
        return this.request('/summary/cache/clear', { method: 'POST' });
    }

    static async summarizePaper(arxivId, summaryType = 'comprehensive', language = 'zh', apiConfig = null) {
        const body = {
            summary_type: summaryType,
            language: language
        };

        // Include API configuration if provided
        if (apiConfig) {
            if (apiConfig.apiKey) body.api_key = apiConfig.apiKey;
            if (apiConfig.model) body.model = apiConfig.model;
            if (apiConfig.baseUrl) body.base_url = apiConfig.baseUrl;
        }

        return this.request(`/summary/summarize-paper/${arxivId}`, {
            method: 'POST',
            body
        });
    }
}

window.API = API;
