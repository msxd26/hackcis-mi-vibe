import { Pipe, PipeTransform } from '@angular/core';
import { marked } from 'marked';

/**
 * Markdown → HTML para los mensajes del bot (como Prompto, con `marked`).
 * El resultado se usa con [innerHTML], que Angular sanitiza automáticamente.
 */
@Pipe({ name: 'markdown' })
export class MarkdownPipe implements PipeTransform {
  transform(text: string | null | undefined): string {
    if (!text) return '';
    return marked.parse(text, { async: false, breaks: true, gfm: true }) as string;
  }
}
