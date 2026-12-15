package com.campusmarket.service;

import com.campusmarket.common.BizException;
import com.campusmarket.entity.SensitiveWord;
import com.campusmarket.mapper.SensitiveWordMapper;
import jakarta.annotation.PostConstruct;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicReference;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;

@Component
public class DfaFilter {

    private static final Logger log = LoggerFactory.getLogger(DfaFilter.class);

    private final SensitiveWordMapper sensitiveWordMapper;
    private final AtomicReference<Node> root = new AtomicReference<>(new Node());
    private final AtomicInteger wordCount = new AtomicInteger();

    public DfaFilter(SensitiveWordMapper sensitiveWordMapper) {
        this.sensitiveWordMapper = sensitiveWordMapper;
    }

    @PostConstruct
    public void init() {
        reload();
    }

    /**
     * 从数据库重建字典树并原子替换。失败时保留旧字典树。
     */
    public int reload() {
        try {
            List<SensitiveWord> words = sensitiveWordMapper.selectList(null);
            Node newRoot = new Node();
            int count = 0;
            if (words != null) {
                for (SensitiveWord word : words) {
                    if (word != null && word.getWord() != null) {
                        String normalized = normalize(word.getWord());
                        if (!normalized.isEmpty()) {
                            insert(newRoot, normalized);
                            count++;
                        }
                    }
                }
            }
            root.set(newRoot);
            wordCount.set(count);
            return count;
        } catch (RuntimeException ex) {
            log.error("Failed to reload sensitive word dictionary; keeping previous dictionary", ex);
            throw BizException.internal("敏感词库刷新失败");
        }
    }

    public boolean contains(String text) {
        if (text == null || text.isEmpty()) {
            return false;
        }
        String normalized = normalize(text);
        Node dictionary = root.get();
        for (int start = 0; start < normalized.length(); start++) {
            Node current = dictionary;
            for (int i = start; i < normalized.length(); i++) {
                Node next = current.children.get(normalized.charAt(i));
                if (next == null) {
                    break;
                }
                current = next;
                if (current.end) {
                    return true;
                }
            }
        }
        return false;
    }

    public int wordCount() {
        return wordCount.get();
    }

    private void insert(Node node, String word) {
        Node current = node;
        for (int i = 0; i < word.length(); i++) {
            char ch = word.charAt(i);
            Node next = current.children.get(ch);
            if (next == null) {
                next = new Node();
                current.children.put(ch, next);
            }
            current = next;
        }
        current.end = true;
    }

    private String normalize(String value) {
        return value.trim().toLowerCase(Locale.ROOT);
    }

    private static final class Node {
        private final Map<Character, Node> children = new HashMap<>();
        private boolean end;
    }
}
