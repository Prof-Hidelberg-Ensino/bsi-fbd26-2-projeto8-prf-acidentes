package prf.prf.service;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import prf.prf.entities.Acidente;
import prf.prf.entities.Pessoa;
import prf.prf.repository.AcidenteRepository;

import java.util.List;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class AcidenteServiceTest {

    @Mock
    AcidenteRepository acidenteRepository;

    @InjectMocks
    AcidenteService acidenteService;

    @Test
    void temQueRetornarComVitimasFataisQuandoSeHaPeloMenosUmObito() {
        Pessoa pessoa1 = new Pessoa();
        pessoa1.setEstadoFisico("Óbito");
        pessoa1.setIdEnvolvido(1L);

        Pessoa pessoa2 = new Pessoa();
        pessoa2.setEstadoFisico("Ileso");
        pessoa2.setIdEnvolvido(2L);
        Acidente acidente = new Acidente();
        acidente.setId(1L);
        acidente.setPessoasEnvolvidas(List.of(pessoa1,pessoa2));
        when(acidenteRepository.findById(1L)).thenReturn(Optional.of(acidente));


        String classificacao = acidenteService.definirClassificacao(1L);

        assertEquals("Com Vítimas Fatais", classificacao);

    }

    @Test
    void temQueRetornaComVitimasFeridasCasoNaoTenhaObitoEPeloMenosUmaFerida(){
        Pessoa pessoa1 = new Pessoa();
        pessoa1.setEstadoFisico("Lesões Leves");
        pessoa1.setIdEnvolvido(1L);

        Pessoa pessoa2 = new Pessoa();
        pessoa2.setEstadoFisico("Ileso");
        pessoa2.setIdEnvolvido(2L);
        Acidente acidente = new Acidente();
        acidente.setId(1L);
        acidente.setPessoasEnvolvidas(List.of(pessoa1,pessoa2));
        when(acidenteRepository.findById(1L)).thenReturn(Optional.of(acidente));


        String classificacao = acidenteService.definirClassificacao(1L);

        assertEquals("Com Vítimas Feridas", classificacao);
    }

    @Test
    void temQueRetornarSemVitimasCasoTenhaApenasIlesos() {
        Pessoa pessoa1 = new Pessoa();
        pessoa1.setEstadoFisico("Ileso");
        pessoa1.setIdEnvolvido(1L);

        Pessoa pessoa2 = new Pessoa();
        pessoa2.setEstadoFisico("Ileso");
        pessoa2.setIdEnvolvido(2L);
        Acidente acidente = new Acidente();
        acidente.setId(1L);
        acidente.setPessoasEnvolvidas(List.of(pessoa1,pessoa2));
        when(acidenteRepository.findById(1L)).thenReturn(Optional.of(acidente));


        String classificacao = acidenteService.definirClassificacao(1L);

        assertEquals("Sem Vítimas", classificacao);
    }
}