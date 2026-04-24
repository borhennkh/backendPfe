import { OnModuleInit } from '@nestjs/common';
import { EntityManager } from 'typeorm';
export declare class AppService implements OnModuleInit {
    private readonly em;
    private readonly logger;
    constructor(em: EntityManager);
    onModuleInit(): Promise<void>;
    getHello(): string;
}
