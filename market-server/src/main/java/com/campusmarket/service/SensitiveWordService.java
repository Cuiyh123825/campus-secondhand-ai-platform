package com.campusmarket.service;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.campusmarket.common.BizException;
import com.campusmarket.dto.AdminDtos;
import com.campusmarket.entity.SensitiveWord;
import com.campusmarket.mapper.SensitiveWordMapper;
import java.time.LocalDateTime;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.stereotype.Service;

@Service
public class SensitiveWordService {

    private final SensitiveWordMapper sensitiveWordMapper;
    private final DfaFilter dfaFilter;

    public SensitiveWordService(SensitiveWordMapper sensitiveWordMapper, DfaFilter dfaFilter) {
        this.sensitiveWordMapper = sensitiveWordMapper;
        this.dfaFilter = dfaFilter;
    }

    public AdminDtos.SensitiveWordResponse add(String rawWord) {
        String word = normalizeWord(rawWord);
        SensitiveWord entity = new SensitiveWord();
        entity.setWord(word);
        entity.setCreatedAt(LocalDateTime.now());
        try {
            sensitiveWordMapper.insert(entity);
        } catch (DuplicateKeyException ex) {
            throw BizException.conflict("敏感词已存在");
        }
        dfaFilter.reload();
        return new AdminDtos.SensitiveWordResponse(entity.getId(), word);
    }

    public void delete(String rawWord) {
        String word = normalizeWord(rawWord);
        SensitiveWord existing = sensitiveWordMapper.selectOne(
                new LambdaQueryWrapper<SensitiveWord>().eq(SensitiveWord::getWord, word));
        if (existing == null) {
            throw BizException.notFound("敏感词不存在");
        }
        sensitiveWordMapper.deleteById(existing.getId());
        dfaFilter.reload();
    }

    public AdminDtos.RefreshResponse refresh() {
        return new AdminDtos.RefreshResponse(dfaFilter.reload());
    }

    private String normalizeWord(String rawWord) {
        if (rawWord == null) {
            throw BizException.badRequest("敏感词不能为空");
        }
        String word = rawWord.trim();
        if (word.isEmpty() || word.length() > 100) {
            throw BizException.badRequest("敏感词长度应为1-100");
        }
        return word;
    }
}
