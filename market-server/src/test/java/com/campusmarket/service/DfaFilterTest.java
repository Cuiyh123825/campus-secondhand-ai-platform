package com.campusmarket.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

import com.campusmarket.common.BizException;
import com.campusmarket.entity.SensitiveWord;
import com.campusmarket.mapper.SensitiveWordMapper;
import java.util.List;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

class DfaFilterTest {

    private SensitiveWordMapper mapper;
    private DfaFilter filter;

    @BeforeEach
    void setUp() {
        mapper = mock(SensitiveWordMapper.class);
        filter = new DfaFilter(mapper);
    }

    @Test
    void matchesCaseInsensitivelyAtAnyStartingPosition() {
        when(mapper.selectList(null)).thenReturn(List.of(word("abx"), word("bc"), word("违禁品")));
        filter.init();

        assertEquals(3, filter.wordCount());
        assertTrue(filter.contains("xxABCxx"));
        assertTrue(filter.contains("这是违禁品。"));
        assertFalse(filter.contains("clean text"));
        assertFalse(filter.contains(null));
        assertFalse(filter.contains(""));
    }

    @Test
    void reloadFailureKeepsPreviousDictionary() {
        when(mapper.selectList(null)).thenReturn(List.of(word("bad")));
        filter.init();
        when(mapper.selectList(null)).thenThrow(new RuntimeException("database down"));

        BizException exception = assertThrows(BizException.class, filter::reload);

        assertEquals(50000, exception.getCode());
        assertTrue(filter.contains("bad"));
        assertEquals(1, filter.wordCount());
    }

    @Test
    void reloadReplacesDictionary() {
        when(mapper.selectList(null)).thenReturn(List.of(word("old")));
        filter.init();
        when(mapper.selectList(null)).thenReturn(List.of(word("new"), word("fresh")));

        assertEquals(2, filter.reload());
        assertFalse(filter.contains("old"));
        assertTrue(filter.contains("new"));
        assertTrue(filter.contains("fresh"));
    }

    private SensitiveWord word(String value) {
        SensitiveWord word = new SensitiveWord();
        word.setId(1L);
        word.setWord(value);
        return word;
    }
}
